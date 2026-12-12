"""Dados sintéticos calibrados pela pesquisa: `python -m plataforma.geradores`, no contêiner da API.

Os números moram em `dados/geradores/parametros.yaml`, com a seção da pesquisa de onde saem; aqui
só a forma de sortear. Mesma semente, mesmos dados: rodar de novo não muda nada.

- segurados: a massa 1:1 do DRAA 2025, direto na tabela `segurados` (base operacional, fora das
  camadas), com CPF de dígito inválido e matrícula com o prefixo dos parâmetros.
- atendimentos: 24 meses de atendimento ao público, que entram pela bronze e são refinados até a
  silver como qualquer arquivo; uma fração vem com defeito de propósito, para a quarentena.
- casos: pedidos de segurados da massa com o requerimento oficial do serviço preenchido em letra
  de forma, no desenho dos formulários do MTPrev, digitalizado ou fotografado; não entram no
  banco, ficam no volume de arquivos para a demonstração e para a ingestão.
"""
