# Contrato: relatório gerencial (RF08, RF09)

Dono: trilha C. Código em `backend/src/plataforma/relatorios/`. A tela de revisão é do painel
(trilha A, #62).

## Rotas

| Rota | Perfil | Resposta |
| --- | --- | --- |
| `POST /relatorios` com `Filtros` no corpo | `analista_gestao` | 201 `Relatorio` |
| `GET /relatorios?situacao=` | `analista_gestao` (todos), `gestor` (só aprovados) | `ResumoRelatorio[]`, do mais recente |
| `GET /relatorios/{id}` | os dois; o gestor recebe 404 no que não foi aprovado | `Relatorio` |
| `PUT /relatorios/{id}/texto` com `{texto}` | `analista_gestao` | `Relatorio` |
| `POST /relatorios/{id}/decisao` com `{decisao, justificativa}` | `analista_gestao` | `Relatorio` |
| `POST /relatorios/{id}/regerar` | `analista_gestao` | `Relatorio` |

`Filtros` é o mesmo dos indicadores: `de`, `ate`, `categoria` e `situacao` (atendimentos),
`servico` e `situacao_solicitacao` (solicitações). A decisão é `aprovar`,
`reprovar` ou `solicitar_correcao`; as duas últimas exigem `justificativa` (sem ela, 422).

Erros: 404 relatório inexistente; 409 ação fora da situação (editar aprovado, aprovar reprovado)
ou aprovação por quem está em `autores`;
502 o modelo falhou ou citou número fora dos indicadores duas vezes; 503 sem modelo configurado;
504 o modelo passou do tempo limite. Como no resto da API, a tela escolhe a frase pelo código.

## `Relatorio`

| Campo | Observação |
| --- | --- |
| `id`, `situacao` | `em_revisao`, `em_correcao`, `reprovado` ou `aprovado` |
| `filtros`, `versao_dados` | O recorte e os dados usados (RF08) |
| `texto`, `alertas`, `versao_atual` | Da versão atual. Alertas: número sem origem e afirmação de causa |
| `quadros` | Os 10 quadros do dashboard congelados na geração, no formato de `/indicadores/{nome}`: a tela mostra dados e gráficos ao lado do texto (RF09) |
| `autores` | Logins de quem gerou o relatório ou escreveu o texto atual: a API recusa a aprovação deles |
| `versoes` | `{numero, texto, autor (agente ou humano), editado_por, modelo, alertas, criada_em}` |
| `revisoes` | `{versao, decisao, justificativa, revisor, em}` |
| `criado_por`, `criado_em`, `atualizado_em` | |

`ResumoRelatorio` é o mesmo sem texto, quadros, versões e revisões.

## Sugestão para a tela (#62)

- Fila: `GET /relatorios?situacao=em_revisao` e `em_correcao`.
- Detalhe: o texto (editável enquanto `em_revisao` ou `em_correcao`) ao lado dos `quadros`, com
  os `alertas` em destaque; as versões e revisões em histórico.
- Ações: aprovar, menos para quem está em `autores`; reprovar e pedir correção com campo de justificativa; regerar quando
  `em_correcao` ou `reprovado`. A geração leva o tempo do modelo (até duas tentativas de 60 s): mostre
  que está em andamento.
- Gestor: só a lista e o detalhe dos aprovados, sem ações.
