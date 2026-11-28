# Catálogo de correlações Cortex XSIAM

Snapshot de 28 de novembro de 2026. Um arquivo JSON para cada uma das 11.973 regras coletadas, organizado por plataforma e serviço. Cada regra vem de um dos seis repositórios revisados no commit registrado no [manifesto](manifest.json). Os [índices por plataforma](Index/) relacionam o ID do catálogo ao arquivo e à fonte.

| Pasta | Uso | Arquivos de regra |
| --- | --- | ---: |
| [Correlations](Correlations/) | Correlações em JSON de um elemento para homologação | 2.514 |
| [Correlations-Conditional](Correlations-Conditional/) | Correlações Sublime que dependem de ingestão personalizada | 52 |
| [References](References/) | Referências por regra com o motivo para aguardar, revisar ou ignorar | 9.407 |

As 37 referências com status **Ignorar • Analytics** documentam detecções nativas que cobrem o comportamento da regra de origem. As 2.023 com status **Reter • revisar Analytics** pedem comparação antes de criar uma correlação. A documentação pública informa o comportamento e os requisitos do detector. Verifique o status e a telemetria do seu tenant em **Threat Management → Detection Rules → Analytics Rules**. Uma busca sem correspondência no catálogo público pode deixar de identificar uma sobreposição local.

## Homologação

1. Abra um JSON de **Correlations**, confira o comentário de pré-requisitos no início da XQL e teste no **Query Center** com uma janela representativa. Para a pasta condicional, o dataset proposto `sublime_mdm_raw` deve conter um Message Data Model completo por linha em `_raw_log`.
2. Compare resultados esperados e benignos, confirme os campos retornados e verifique a cobertura do Analytics e das regras locais.
3. Importe um arquivo em **Threat Management → Detection Rules → Correlations → Import**. Os arquivos seguem a estrutura de exportação da interface e saem desabilitados. IDs numéricos identificam os arquivos deste lote. Valide o comportamento de importação e os IDs gerados no tenant.
4. Revise severidade, categoria, mapeamento de campos, janela, frequência e necessidade de supressão antes de habilitar. O padrão do lote é 10 minutos de janela e frequência no fuso America/Sao_Paulo. Janelas mais longas de origem são mantidas quando mapeadas. As 78 regras Snowflake adaptadas usam janela e cron de duas horas, com o fim da janela do XSIAM como referência. A configuração de alerta das fontes externas pode ter frequência, deduplicação, limiar e granularidade diferentes.

Os testes do lote verificaram o JSON, a unicidade dos arquivos e IDs e os parâmetros necessários para importar. O compilador e a importação do tenant ainda precisam ser verificados. Priorize as detecções adequadas à sua cobertura. A Palo Alto documenta um limite de 1.200 correlações agendadas personalizadas que podem ficar ativas simultaneamente.

## Atribuição

Os JSONs de correlação são adaptações para XQL. A fonte e a licença estão registradas no campo de descrição, e a autoria original está indicada no índice e na descrição quando fornecida. Os alertas derivados do Sigma preservam a autoria. Consulte [Licenses](Licenses/) para os textos e avisos aplicáveis por fonte. As adaptações Anvilogic e o código de tradução correspondente neste pacote seguem a GPL-3.0-only, com os arquivos de origem copiados no diretório de licença. As demais adaptações seguem os termos identificados para cada fonte. O catálogo é mantido separadamente das correlações anteriores do repositório.

## Referências

- [Planilha Rulehound MITRE ATT&CK Detection Rules](https://docs.google.com/spreadsheets/d/1P47cptGeHkjCbmeWXQ7wiQavjTa6DgeZxRW9H6hC4sY/edit)
- [Cortex XSIAM | Create a correlation rule](https://cortex-docs.paloaltonetworks.com/cortex-xsiam/detect-investigate-and-respond-to-threats/threat-management/detection-rules/what-are-detection-rules/whats-a-correlation-rule/create-a-correlation-rule)
- [Cortex Analytics Alert Reference](https://cortex-docs.paloaltonetworks.com/analytics-alerts/alerts-by-name)
- [Cortex XSIAM | View and manage Analytics rules](https://cortex-docs.paloaltonetworks.com/cortex-xsiam/detect-investigate-and-respond-to-threats/threat-management/analytics/view-and-manage-analytics-rules)
