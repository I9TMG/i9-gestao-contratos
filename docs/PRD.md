# PRD — Super App de Gestão de Contratos (I9TMG) · v0.1

> Texto extraído do PDF original (PRD_Super_App_Gestao_Contratos_I9TMG.pdf). A versão oficial é o PDF.

```text
 I9TMG / PRODUTO DIGITAL / V0.1




 Super App de Gestão de
 Contratos
 Documento de requisitos de produto (PRD) e briefing técnico para Claude
 Code

 Objetivo: centralizar a elaboração de boletins de medição (BM), o controle de faturamento e residual
 contratual, a gestão de custos e a projeção de resultado dos projetos industriais.



   Pilar                          Resultado esperado


   Contratos e medições           Transformar o escopo contratado em itens mensuráveis, rastreáveis e
                                  aprováveis.


   Receita e caixa                Controlar o que foi medido, faturado, recebido e o que ainda falta realizar.


   Custos e margem                Acompanhar orçamento, custos realizados e comprometidos, custo a concluir e
                                  margem final.



 Diretriz central
 O aplicativo é uma camada de controladoria de projetos, não um substituto do ERP OMIE. Deve
 permitir visão consolidada da carteira e detalhamento por contrato, item e centro de custo.

 Natureza do documento
 Proposta inicial para validação. Regras fiscais, modelos de BM, integrações e critérios de apropriação
 deverão ser confirmados com a empresa. Exemplos são fictícios.

 30 de novembro de 2026 | Versão 0.1




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                              1
 01 / Estrutura funcional e navegação
   Menu principal                 Funcionalidade


   Dashboard                      Carteira, saldos, faturamento mensal, custos, margens, alertas e filtros.


   Contratos                      Cadastro, EAP, itens, condições comerciais, versões e documentos.


   Boletins de medição            Elaboração, revisão, aprovação, anexos e exportação.


   Faturamento                    Notas fiscais próprias e diretas, conciliação, previsão e residual.


   Recebimentos                   Vencimentos, baixas, retenções, inadimplência e fluxo de caixa.


   Gestão de custos               Orçamento, realizado, compromissos, estimativa a concluir e projeção.


   Aditivos e pleitos             Escopo adicional, negociação, aprovações e custos relacionados.


   Relatórios                     Curva S, desempenho mensal, histórico de margens e exportações.


   Administração                  Usuários, permissões, categorias, modelos e integração ERP.



 Experiência de uso
 Interface desktop-first, responsiva para consultas e medições em campo. Barra lateral, seleção
 global de contrato e período, tabelas com busca, filtros, ordenação, exportação e detalhamento por
 clique. Dentro de cada contrato, abas Resumo, Itens, BM, Faturamento, Custos, Aditivos,
 Documentos e Histórico.

 Identidade visual sugerida
 Visual corporativo industrial, azul-marinho, branco e cinza; verde para evolução favorável e
 vermelho para desvios. Confirmar identidade oficial da I9TMG antes de finalizar. Não usar cores
 como único indicador de status.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                           2
 02 / Cadastro e estrutura contratual
 Cada contrato deve possuir código único, cliente, unidade, projeto, responsável, pedido de compra,
 moeda, datas, valor bruto e líquido, condições de pagamento, impostos, adiantamento, retenções e
 regras de faturamento direto. Anexar contrato, propostas e pedidos.

 Estrutura analítica (EAP)
 Permitir níveis hierárquicos: contrato > pacote > item > subitem. Exemplo: Planta de mistura >
 fornecimento > elevador de canecas. Cada item contém código, descrição, unidade, quantidade,
 preço unitário, valor, critério de medição, peso de avanço e vínculos de custo.

 Regras de cadastro
 Importação Excel com prévia, mapeamento de colunas, validação de duplicidades e relatório de
 erros. A soma dos itens deve reconciliar com o total comercial; diferenças precisam de justificativa.
 Separar baseline original e revisões aprovadas. Não sobrescrever histórico.

 Aditivos e pleitos
 Registrar tipo (acréscimo, supressão, reajuste), descrição, valor bruto/líquido, impacto de custo,
 evidências, responsável e status. Somente aditivos aprovados alteram a base contratual. Pleitos em
 negociação entram apenas em cenários, nunca em receita contratada.

 Campos mínimos por item

   Campo                          Regra


   Quantidade e unidade           UN, kg, t, m, m², HH, verba, percentual ou marco.


   Valor                          Quantidade × preço unitário, ou valor fixo definido no contrato.


   Critério de medição            Quantidade, percentual incremental/acumulado ou marco ponderado.


   Vínculo financeiro             Faturamento próprio, direto ou misto com alocação explícita.


   Vínculo de custo               Mapeamento para um ou mais pacotes/centros de custo.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                      3
 03 / Elaborador de boletim de medição
 Criar BM por contrato, competência, período inicial/final, número sequencial e revisão. Carregar itens
 elegíveis e saldo anterior aprovado. Permitir edição em grade, importação de avanço e anexos de
 evidências por item.

   Coluna                         Descrição


   Item / descrição / unidade     Identificação do escopo contratado.


   Quantidade / valor             Base vigente aplicável ao BM.
   contratado


   Anterior                       Quantidade, percentual e valor acumulado aprovado.


   Atual                          Incremento proposto e valor calculado.


   Acumulado                      Anterior + atual.


   Residual                       Contratado menos acumulado.


   Evidências / observações       Relatórios, fotos, RDO, justificativas e glosas.



 Exemplo de cálculo
 Item fabricação: R$ 2.500.000; anterior 30% = R$ 750.000; atual 15% = R$ 375.000; acumulado
 45% = R$ 1.125.000; residual = R$ 1.375.000. A aprovação parcial deve registrar o valor aceito e o
 valor glosado separadamente.

 Fluxo de aprovação
 Rascunho → revisão interna → enviado ao cliente → aprovado / parcialmente aprovado / devolvido →
 liberado para faturamento. Controle de notas fiscais ocorre em entidade própria, pois um BM pode
 ter várias notas e vice-versa.

 Validações e exportação
 Impedir medição acima do saldo, dupla aprovação, edição de BM aprovado e conflito entre
 rascunhos concorrentes. Correções por revisão ou estorno auditável. Gerar PDF e XLSX por modelo
 de cliente, com cabeçalho, assinaturas, totais, histórico e anexos. Prévia antes da emissão.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                       4
 04 / Faturamento, residual e caixa
 Distinguir avanço físico, medição proposta, medição aprovada, faturamento próprio, faturamento
 direto e recebimento. Não assumir que todos acontecem na mesma competência.

   Indicador                      Regra de negócio


   Contrato vigente               Original + aditivos aprovados - supressões + reajustes aprovados.


   Residual a medir               Contrato vigente - medições aprovadas acumuladas.


   Residual a faturar             Base contratual faturável - faturamento válido acumulado, na mesma base.


   Medido não faturado            Medição aprovada sem cobertura de faturamento, por alocação de itens.


   Faturado a receber             Contas a receber válidas menos baixas e ajustes, considerando retenções.


   Previsão mensal                Distribuição do saldo faturável por data prevista, com baseline e
                                  reprogramação.



 Casos especiais obrigatórios
 Adiantamentos: registrar emissão e recebimento separadamente da amortização em BM, evitando
 faturar novamente o valor já coberto. Retenções: controlar valor retido, condição de liberação e
 vencimento. Glosas: não integrar medição aprovada até aceite. Cancelamento de NF: reverter
 alocações e atualizar saldo.

 Faturamento direto: registrar fornecedor, nota, valor, item e efeito no contrato. Manter visão do valor
 econômico total e visão de receita própria. Confirmar se cada valor direto abate o contrato e como
 afeta custos, tributos e margem. Não duplicar receita nem custo.

 Exemplo simplificado
 Contrato de R$ 10 mi, sem adiantamentos ou faturamento direto: R$ 6 mi medidos, R$ 4,5 mi
 faturados, R$ 3,5 mi recebidos. Residual a medir = R$ 4 mi; medido não faturado = R$ 1,5 mi;
 residual a faturar = R$ 5,5 mi; faturado a receber = R$ 1 mi.

 Fluxo de caixa
 Projetar entradas por previsão de NF, prazo de pagamento e retenções; saídas por contas a pagar e
 estimativas de custo com calendário. Exibir realizado e previsto por mês, sem confundir caixa com
 resultado econômico.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                          5
 05 / Gestão de custos e rentabilidade
   Dimensão                       Definição


   Orçamento original             Custo aprovado na venda, preservado como baseline.


   Orçamento vigente              Baseline mais alterações de orçamento formalmente aprovadas.


   Realizado                      Custo incorrido/apropriado por competência, não apenas pago.


   Comprometido em aberto         Pedidos e contratos ainda não apropriados, líquidos de cancelamentos.


   A comprometer                  Estimativa do restante ainda não coberto por compromissos.


   Custo final projetado (EAC)    Realizado + comprometido em aberto + a comprometer.


   Resultado projetado            Receita líquida própria projetada - EAC na mesma base econômica.


   Margem projetada               Resultado projetado / receita líquida própria projetada × 100.



 Categorias sugeridas
 Engenharia; matéria-prima; componentes comerciais; mão de obra de fábrica; terceiros; pintura;
 mão de obra de montagem; hospedagem e alimentação; equipamentos de montagem; guindastes;
 logística; comissionamento; retrabalho/RNC; garantias; indiretos apropriados.

 Operação
 Importar orçamento analítico. Registrar ou importar custo com contrato, centro de custo, categoria,
 fornecedor, documento, pedido, competência e valor. Apropriar mão de obra por HH × taxa definida.
 Permitir rateio de despesas compartilhadas com trilha de auditoria.

 Ao apropriar um pedido, reduzir seu saldo comprometido em aberto. Evitar dupla contagem.
 Capturar snapshots mensais do EAC, justificativa de desvios e aprovação do gestor.

 Exemplo
 Receita líquida R$ 10 mi; orçamento R$ 7,5 mi; realizado R$ 4,2 mi; comprometido R$ 2,1 mi; a
 comprometer R$ 1,8 mi. EAC = R$ 8,1 mi; margem final = 19%, contra 25% original; perda de 6
 pontos percentuais.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                       6
 06 / Dashboards e inteligência gerencial
 Visão carteira e contrato
 Cards: valor original e vigente, faturamento próprio e direto, medição aprovada, residual a
 medir/faturar, contas a receber, custos realizados, EAC, resultado e margem projetada. Consolidar
 margem pela razão entre resultado total e receita total, não pela média simples das margens.

 Gráficos: faturamento previsto x realizado mensal, custos por categoria, evolução de margem,
 carteira por cliente, aging de BM e de recebíveis. Curva S com avanço físico previsto/real,
 faturamento acumulado e consumo do orçamento. Identificar denominadores e datas de corte.

 Alertas configuráveis

   Alerta                         Exemplo de condição


   Margem                         Queda superior a 3 pontos percentuais.


   BM                             Mais de 10 dias aguardando aprovação.


   Faturamento                    BM liberado há mais de 5 dias sem faturamento.


   Recebimento                    Título vencido com saldo em aberto.


   Custo                          EAC superior ao orçamento vigente.


   Encerramento                   Contrato próximo do fim ou concluído com residual.



 IA e simulação
 Assistente pode consultar dados autorizados, resumir desvios, sugerir classificação de custos e
 extrair dados de documentos para revisão humana. Simular aditivos, atrasos, custos extras e efeitos
 na margem sem alterar dados oficiais. Cálculos financeiros devem ser determinísticos no backend.
 Nunca permitir aprovação ou lançamento financeiro autônomo por IA.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                    7
 07 / Arquitetura e modelo de dados
 Stack sugerida, sujeita à validação do ambiente existente: Next.js + TypeScript, Tailwind CSS,
 PostgreSQL/Supabase (Auth, Storage, RLS), Recharts, GitHub e hospedagem Vercel ou equivalente.
 Claude Code como ferramenta de desenvolvimento.

   Entidade                       Relacionamentos / finalidade


   clientes, contratos            Cliente 1:N contratos; contrato vinculado a organização.


   itens_contrato, revisoes       EAP hierárquica, valores e versões contratuais.


   aditivos, pleitos              Contrato 1:N; itens e impactos associados.


   bms, bm_itens                  Contrato 1:N BM; BM 1:N itens; aprovação e revisão.


   notas_fiscais, alocacoes_nf    Alocação N:M entre NF e itens/BM; tipo próprio/direto.


   titulos, recebimentos          NF 1:N títulos; título 1:N baixas e ajustes.


   orcamentos, custos             Contrato/EAP/categoria; baseline e apropriações.


   compromissos, apropriacoes     Pedidos e vínculo com custos para calcular saldo aberto.


   previsoes, snapshots           Previsão mensal, versões e projeções históricas.


   usuarios, permissoes,          Escopo por organização, contrato, papel e ação.
   auditoria


   documentos, integracoes        Arquivos, IDs externos, logs e reconciliação.



 Requisitos técnicos
 Usar UUID, valores monetários em decimal/numeric, datas de competência independentes de
 timestamps, timezone America/Sao_Paulo, BRL e pt-BR. Definir arredondamento e reconciliação por
 centavos. Validação no servidor, transações atômicas, restrições de integridade e idempotência.
 Migrations, seed fictício, testes e documentação versionados.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                8
 08 / Integração, segurança e governança
 OMIE
 OMIE permanece como fonte administrativa de notas fiscais, pedidos, contas a pagar/receber e
 fornecedores, conforme disponibilidade e configuração. O app mantém contratos, BMs, orçamentos e
 projeções. Começar por importação Excel/CSV e evoluir para leitura via API após validar endpoints e
 identificação de projetos/centros de custo.

 Sincronização com IDs externos únicos, importação incremental, log de falhas, reprocessamento
 idempotente e tela de conciliação. Não enviar lançamentos ao ERP sem autorização explícita.
 Credenciais somente no servidor e em variáveis de ambiente seguras.

   Perfil                         Escopo proposto


   Diretoria                      Carteira completa, custos, margens e aprovações.


   Gestor de contrato             Contratos atribuídos, revisão e projeção de custos.


   PCP / Planejamento             Avanço físico e elaboração de BM.


   Coordenação de obra            Medições, evidências e dados de campo.


   Comercial                      Cadastro contratual, aditivos e pleitos.


   Suprimentos                    Pedidos, compromissos e categorias autorizadas.


   Financeiro                     NF, títulos, baixas e conciliação.


   Cliente (fase futura)          Apenas documentos e BMs autorizados do próprio contrato.



 Segurança
 Autenticação, autorização no backend e RLS, isolamento entre organizações e contratos, visibilidade
 de margens por papel, logs imutáveis de alterações relevantes, backups testados, gestão de sessão
 e acesso a documentos por URLs temporárias. Aplicar minimização de dados e LGPD. Não usar dados
 reais em ambiente de testes sem autorização.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                    9
 09 / Roadmap e critérios de aceite
   Etapa                          Entrega verificável


   1. Fundação                    Login, permissões, banco, clientes, contratos, EAP e importação.


   2. BM                          Cálculo por item, histórico, aprovação, PDF/XLSX e validação de saldo.


   3. Receita                     NF própria/direta, alocações, adiantamentos, residual, títulos e previsão.


   4. Custos                      Orçamento, realizado, comprometido, estimativa a concluir e margem.


   5. Integração                  Importação conciliada, validação API OMIE e sincronização controlada.


   6. Gestão                      Dashboards, alertas, snapshots, simulador e assistente de IA.



 Testes de aceite mínimos
 1. Importar contrato e reconciliar itens com valor total.
 2. Aprovar BM parcial sem exceder saldo; impedir alteração direta após aprovação.
 3. Faturar um BM em duas notas, cancelar uma e recompor o residual.
 4. Registrar adiantamento e amortizar sem duplicar faturamento.
 5. Registrar faturamento direto sem inflar receita própria.
 6. Apropriar parcialmente um pedido e reduzir compromisso em aberto.
 7. Reproduzir EAC e margem do exemplo de custos.
 8. Impedir acesso a contrato não autorizado e validar isolamento de dados.
 9. Exportar BM com valores reconciliados e histórico de revisão.

 Decisões pendentes
 Validar modelos reais de BM e planilhas, tratamento tributário, faturamento direto, adiantamentos,
 critérios de rateio/HH, responsáveis de aprovação, centros de custo OMIE e infraestrutura de
 produção. Não bloquear o protótipo: usar dados sintéticos e hipóteses claramente registradas.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                            10
 10 / Instrução inicial para o Claude Code
 Utilize o presente PRD como referência de produto. Atue como arquiteto de software e
 desenvolvedor full stack sênior. O objetivo é construir um aplicativo funcional, modular, auditável e
 preparado para evolução, não apenas um protótipo visual.

 Primeira execução solicitada
 Inspecione o repositório existente antes de propor mudanças. Preserve funcionalidades já
 implementadas. Caso esteja vazio, proponha estrutura inicial compatível com a stack sugerida. Crie
 um plano de implementação por etapas e registre as decisões técnicas e hipóteses.

 Produza inicialmente: (1) mapa de telas e fluxos; (2) modelo relacional com cardinalidades e
 restrições; (3) matriz de permissões; (4) regras de cálculo e casos de teste; (5) plano de migrações,
 APIs e componentes; (6) backlog priorizado com critérios de aceite.

 Implementação
 Inicie pela fundação e pelo módulo de contratos, com dados de demonstração. Em seguida
 implemente BM, faturamento e custos na ordem do roadmap. Cada etapa deve incluir testes,
 migrations, validação no servidor, estados de carregamento/erro e instruções de execução. Não
 adicionar dependências, integrações externas ou recursos pagos sem justificar.

 Arquivos de referência sugeridos
 Manter README.md para execução; CLAUDE.md para convenções e regras invariantes; docs/PRD.md
 para requisitos; docs/DECISIONS.md para decisões; docs/DATA_MODEL.md para entidades e
 relacionamentos. Manter .env.example sem segredos.

 Restrições de negócio não negociáveis
 Não duplicar valores entre BM, faturamento e custos. Não tratar faturamento como recebimento.
 Não alterar histórico aprovado sem revisão/estorno. Não incluir pleitos não aprovados em receita
 contratada. Não expor custos/margens a perfis não autorizados. Não usar IA para substituir cálculos
 financeiros.

 Antes de implementar regras fiscais ou integrações reais, apresente as dúvidas que dependem de
 validação humana. Use dados fictícios até a autorização para produção.




I9TMG | Super App de Gestão de Contratos | PRD v0.1                                                      11
```
