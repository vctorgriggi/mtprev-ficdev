import logging

_SAIDA = "plataforma"


def mostrar_logs() -> None:
    """Uvicorn e arq só configuram os próprios loggers; sem isto o que a plataforma registra
    (desfecho do agente e do chatbot, métricas) não aparece."""
    plataforma = logging.getLogger("plataforma")
    plataforma.setLevel(logging.INFO)
    if any(h.get_name() == _SAIDA for h in plataforma.handlers):
        return
    saida = logging.StreamHandler()
    saida.set_name(_SAIDA)
    saida.setFormatter(logging.Formatter("%(asctime)s: %(name)s: %(message)s", "%H:%M:%S"))
    plataforma.addHandler(saida)
