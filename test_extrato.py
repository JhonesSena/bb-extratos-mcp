import sys
import os

# Adiciona o diretório src ao path para permitir importação
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from services.extrato_service import BBExtratoSkill

# --- SCRIPT DE EXECUÇÃO (O "TESTE" DO GITHUB) ---
if __name__ == "__main__":
    skill = BBExtratoSkill()
    
    # Executando com dados de Homologação
    resultado = skill.consultar_extrato(
        agencia="1505", 
        conta="1348", 
        data_inicio="19/04/2023", 
        data_fim="23/04/2023"
    )

    if resultado:
        print("\n" + "="*40)
        print("🏆 RESULTADO BPO FINANCEIRO DE ELITE")
        print("="*40)
        print(f"📊 Lançamentos: {resultado['resumo']['total_itens']}")
        print(f"💰 Entradas: R$ {resultado['resumo']['entradas']}")
        print(f"💸 Saídas:   R$ {resultado['resumo']['saidas']}")
        print(f"⚖️ Balanço:  R$ {resultado['resumo']['fluxo_caixa']}")
        print("="*40)
        print("🚀 Skill pronta para integração com IA.")