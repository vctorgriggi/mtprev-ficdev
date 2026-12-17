"""Bronze → silver → gold, para os dados que alimentam dashboard e relatório.

- bronze: `carregar` guarda cada linha do arquivo como chegou; o mesmo arquivo não entra duas vezes.
- silver: `refinar` passa cada registro bronze pelo contrato do conjunto. O que passa vira linha
  tipada, ligada ao registro de origem; o que não passa (inválido, ausente, duplicado) vai para
  `silver.rejeitados` com o motivo. Rodar de novo só processa o que ainda não foi processado.
- gold: views SQL sobre a silver, criadas nas migrações; dashboard e relatório leem só delas.

O refino também roda no Apache Spark (`spark.py`, `refinar CONJUNTO --motor spark`), com a mesma
validação e o mesmo resultado.

Conjunto novo: contrato em `contratos/`, modelo silver em `persistencia/modelos.py` com as colunas
do contrato mais `registro_id`, uma entrada em `conjuntos.CONJUNTOS`, e as views gold numa migração.
"""
