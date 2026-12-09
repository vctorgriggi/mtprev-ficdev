"""O que sai do texto do cidadão antes de ir a um modelo externo (Final, requisitos
transversais: minimizar o que se envia). Nem o chatbot nem o agente de pedidos precisam de dado
pessoal para orientar ou propor; o texto original fica no banco, para o servidor."""

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
_TELEFONE = re.compile(r"(?<!\d)(?:\(?\d{2}\)?[\s-]?)?9?\d{4}[\s.-]\d{4}(?!\d)")
# Matrícula, RG, NIS e afins: sete ou mais dígitos seguidos.
_NUMERO_LONGO = re.compile(r"(?<!\d)\d{7,}(?!\d)")


def mascarar(texto: str) -> str:
    texto = _EMAIL.sub("[e-mail]", texto)
    texto = _CPF.sub("[CPF]", texto)
    texto = _TELEFONE.sub("[telefone]", texto)
    return _NUMERO_LONGO.sub("[número]", texto)
