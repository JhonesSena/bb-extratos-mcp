import os
import logging
import requests
from dotenv import load_dotenv
from datetime import datetime

# Configuração de Log de Elite
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class BBExtratoSkill:
    def __init__(self):
        load_dotenv()
        self.env = os.getenv("BB_ENV", "homologation")
        self.base_url = (
            "https://api-extratos.bb.com.br/extratos/v1" 
            if self.env == "production" 
            else "https://api.hm.bb.com.br/extratos/v1"
        )
        
        # Configuração de Segurança (mTLS)
        self.cert = (os.getenv("BB_CERT_PATH"), os.getenv("BB_KEY_PATH"))
        self.app_key = os.getenv("BB_DEVELOPER_KEY")
        
        # Sessão persistente para performance
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "gw-dev-app-key": self.app_key
        })

    def _formatar_data_bb(self, data_str: str) -> str:
        """Converte DD/MM/AAAA para o padrão DDMMAAAA do BB."""
        return data_str.replace("/", "").lstrip("0")

    def consultar_extrato(self, agencia: str, conta: str, data_inicio: str, data_fim: str):
        """Busca o extrato com paginação automática (Loop de Elite)."""
        lista_lancamentos = []
        pagina_atual = 1
        tem_proxima = True

        logger.info(f"🚀 Iniciando BPO Skill - Ag: {agencia} Cc: {conta}")

        while tem_proxima:
            params = {
                "dataInicioSolicitacao": self._formatar_data_bb(data_inicio),
                "dataFimSolicitacao": self._formatar_data_bb(data_fim),
                "numeroPaginaSolicitacao": pagina_atual,
                "quantidadeRegistroPaginaSolicitacao": 200
            }

            headers = {}
            if self.env != "production":
                # Header obrigatório para Massa de Teste em Homologação
                headers["x-br-com-bb-ipa-mciteste"] = "178961031"

            try:
                response = self.session.get(
                    f"{self.base_url}/conta-corrente/agencia/{agencia}/conta/{conta}",
                    params=params,
                    cert=self.cert,
                    headers=headers,
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()

                lancamentos = data.get("listaLancamento", [])
                lista_lancamentos.extend(lancamentos)

                logger.info(f"✅ Página {pagina_atual} processada. ({len(lancamentos)} lançamentos)")

                # Lógica de Paginação
                proxima = data.get("numeroPaginaProximo", 0)
                if proxima > 0:
                    pagina_atual = proxima
                else:
                    tem_proxima = False

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 404:
                    logger.warning("⚠️ Nenhum dado encontrado para o período.")
                    return None
                logger.error(f"❌ Erro na API BB: {e.response.text}")
                break
            except Exception as e:
                logger.error(f"❌ Erro Inesperado: {str(e)}")
                break

        return self._enriquecer_dados(lista_lancamentos)

    def _enriquecer_dados(self, lancamentos: list):
        """Transforma dados brutos em inteligência para BPO Financeiro."""
        creditos = sum(l['valorLancamento'] for l in lancamentos if l['indicadorSinalLancamento'] == 'C')
        debitos = sum(l['valorLancamento'] for l in lancamentos if l['indicadorSinalLancamento'] == 'D')

        return {
            "resumo": {
                "total_itens": len(lancamentos),
                "entradas": round(creditos, 2),
                "saidas": round(debitos, 2),
                "fluxo_caixa": round(creditos - debitos, 2),
                "timestamp_analise": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            },
            "detalhes": lancamentos
        }
