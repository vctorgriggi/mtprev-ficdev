from datetime import datetime
from typing import Annotated, Literal, Self

from fastapi import UploadFile
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from plataforma.auditoria.esquemas import AssistenteNoPedido
from plataforma.contratos.acervo import AcaoAcervo, DocumentoAcervo, SituacaoAcervo
from plataforma.contratos.anexos import AnexoResumo, ComplementacaoResumo
from plataforma.contratos.atendimento import Avaliacao
from plataforma.contratos.dicionario import PADRAO_PROTOCOLO, DicionarioResposta
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    EtapaPublica,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)

# Nove dígitos começando por 9, depois de um DDD, que não tem zero.
CelularBrasileiro = Annotated[str, StringConstraints(pattern=r"^[1-9]{2}9\d{8}$")]


class NovaSolicitacaoDoSegurado(BaseModel):
    """Na área logada o vínculo com o segurado vem da sessão, não de um CPF digitado."""

    model_config = ConfigDict(extra="forbid")

    servico: CodigoServico
    texto: str = Field(
        default="",
        max_length=5000,
        description="Obrigatório quando nenhum áudio for enviado; se preenchido, ao menos 3 chars",
    )
    whatsapp: CelularBrasileiro | None = Field(
        default=None,
        description="DDD e celular, só dígitos: recebe o link e os avisos do andamento do pedido",
    )
    arquivos: list[UploadFile] = Field(
        default_factory=list, description="PDF, DOCX, XLSX, CSV, JSON ou áudio"
    )

    @model_validator(mode="after")
    def _texto_de_tres_letras(self) -> Self:
        # Texto ou áudio é regra da rota, que conhece o tipo real de cada anexo.
        limpo = self.texto.strip()
        if limpo and len(limpo) < 3:
            raise ValueError("escreva pelo menos 3 caracteres")
        return self


class NovaSolicitacao(BaseModel):
    """O pedido do portal, sem login. O canal não vem do cliente: um "area_segurado" informado
    aqui faria o painel tratar como autenticado quem não entrou."""

    model_config = ConfigDict(extra="forbid")

    servico: CodigoServico
    texto: str = Field(
        default="",
        max_length=5000,
        description="Obrigatório quando nenhum áudio for enviado; se preenchido, ao menos 3 chars",
    )
    cpf: str | None = Field(
        default=None,
        pattern=r"^\d{11}$",
        description=(
            "Informado, não verificado: o painel mostra o cadastro com este CPF; não dá acesso"
            " ao pedido"
        ),
    )
    whatsapp: CelularBrasileiro | None = Field(
        default=None,
        description="DDD e celular, só dígitos: recebe o link e os avisos do andamento do pedido",
    )
    arquivos: list[UploadFile] = Field(
        default_factory=list, description="PDF, DOCX, XLSX, CSV, JSON ou áudio"
    )

    @model_validator(mode="after")
    def _texto_de_tres_letras(self) -> Self:
        # Texto ou áudio é regra da rota, que conhece o tipo real de cada anexo.
        limpo = self.texto.strip()
        if limpo and len(limpo) < 3:
            raise ValueError("escreva pelo menos 3 caracteres")
        return self


class EventoHistorico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    de: SituacaoSolicitacao | None
    para: SituacaoSolicitacao
    ator_tipo: TipoAtor
    perfil: Perfil | None
    justificativa: str | None
    em: datetime


class SolicitacaoResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    protocolo: str
    servico_codigo: CodigoServico
    situacao: SituacaoSolicitacao
    canal: Canal
    criada_em: datetime
    atualizada_em: datetime


class PaginaSolicitacoes(BaseModel):
    """Uma página da fila e quantas solicitações o filtro encontrou ao todo."""

    itens: list[SolicitacaoResumo]
    total: int


class CadastroDoSolicitante(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    matricula: str
    nome: str


class SolicitanteDoPedido(BaseModel):
    """Quem fez o pedido. `verificado` só no pedido da área do segurado, que vem do login; no
    portal o CPF é o que a pessoa digitou, e o cadastro com ele é o que o servidor confere."""

    model_config = ConfigDict(from_attributes=True)

    cpf: str
    verificado: bool
    cadastro: CadastroDoSolicitante | None


class SolicitacaoDetalhe(SolicitacaoResumo):
    texto_original: str
    historico: list[EventoHistorico]
    arquivos: list[AnexoResumo]
    complementacoes: list[ComplementacaoResumo]
    dicionario: DicionarioResposta | None = None
    autores_da_minuta: list[str] = Field(
        default_factory=list, description="Logins de quem a escreveu e, por isso, não a aprova"
    )
    solicitante: SolicitanteDoPedido | None = None


class EdicaoMinuta(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    texto: str = Field(min_length=1, max_length=5000)
    versao: int = Field(ge=1, description="A versão do dicionário que o revisor editou")


class DecisaoRevisao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decisao: Literal["aprovada", "reprovada", "em_correcao", "aguardando_complementacao"]
    justificativa: str | None = Field(default=None, max_length=2000)
    versao: int = Field(ge=1, description="A versão do dicionário que o revisor leu")
    pendencias: list[Annotated[str, Field(min_length=1, max_length=500)]] = Field(
        default_factory=list,
        max_length=20,
        description="Só no pedido de complementação: o que o solicitante vai ver",
    )

    @model_validator(mode="after")
    def _justifica(self) -> Self:
        if self.decisao != "aprovada" and not (self.justificativa or "").strip():
            raise ValueError("só a aprovação dispensa justificativa")
        self.pendencias = [p.strip() for p in self.pendencias if p.strip()]
        pede_complementacao = self.decisao == "aguardando_complementacao"
        if pede_complementacao and not self.pendencias:
            raise ValueError("diga ao solicitante o que falta")
        if not pede_complementacao and self.pendencias:
            raise ValueError("só o pedido de complementação leva pendências")
        return self


class SolicitacaoRegistrada(BaseModel):
    """Resposta pública da abertura. O código só aparece aqui; o banco guarda o hash."""

    protocolo: str
    situacao: SituacaoSolicitacao
    criada_em: datetime
    codigo_acompanhamento: str
    aviso_whatsapp: bool = Field(
        description="O link do pedido está a caminho do WhatsApp informado"
    )


class ConsultaAndamento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protocolo: str = Field(pattern=PADRAO_PROTOCOLO)
    codigo: str = Field(min_length=8, max_length=20)


class ComplementacaoDoSegurado(BaseModel):
    """O que o solicitante responde às pendências: texto, arquivos ou os dois. Na área logada a
    sessão diz de quem é o pedido."""

    model_config = ConfigDict(extra="forbid")

    texto: str = Field(default="", max_length=5000)
    arquivos: list[UploadFile] = Field(
        default_factory=list, description="PDF, DOCX, XLSX, CSV, JSON ou áudio"
    )

    @model_validator(mode="after")
    def _algo_enviado(self) -> Self:
        if not self.texto.strip() and not self.arquivos:
            raise ValueError("envie um texto ou um arquivo")
        return self


class NovaComplementacao(ComplementacaoDoSegurado):
    """Pelo portal, sem login: protocolo e código dizem de quem é o pedido."""

    protocolo: str = Field(pattern=PADRAO_PROTOCOLO)
    codigo: str = Field(min_length=8, max_length=20)


class EtapaAndamento(BaseModel):
    etapa: EtapaPublica
    em: datetime


class AndamentoPublico(BaseModel):
    """O que o cidadão vê com protocolo e código: a etapa, nunca a situação interna; sem texto,
    sem quem mexeu, sem justificativa."""

    protocolo: str
    servico_codigo: CodigoServico
    etapa: EtapaPublica
    criada_em: datetime
    etapas: list[EtapaAndamento]
    # De `DicionarioResposta.resposta_publica`: a resposta só depois de entregue.
    resposta: str | None = None
    fontes: list[str] = Field(default_factory=list)
    pendencias: list[str] = Field(default_factory=list)
    # De `auditoria.passos_publicos`: o agente no pedido, sem nada do que só o servidor vê.
    assistente: AssistenteNoPedido = Field(default_factory=AssistenteNoPedido)


class Credenciais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=120)
    senha: str = Field(min_length=1, max_length=200)


class UsuarioLogado(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    login: str
    nome: str
    perfil: Perfil
    troca_senha_pendente: bool


class NovoNome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=3, max_length=120)


class TrocaSenha(BaseModel):
    model_config = ConfigDict(extra="forbid")

    atual: str = Field(min_length=1, max_length=200)
    nova: str = Field(min_length=12, max_length=200)


class ContaPainel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    login: str
    nome: str
    perfil: Perfil
    ativo: bool
    troca_senha_pendente: bool
    ultimo_acesso_em: datetime | None
    criado_em: datetime


def _perfil_de_conta(perfil: Perfil) -> Perfil:
    # O coringa é só da conta de apresentação, que `usuarios_demo` cria: o admin não o distribui.
    if perfil is Perfil.CORINGA:
        raise ValueError("o perfil coringa não se atribui pelo painel")
    return perfil


PerfilDeConta = Annotated[Perfil, AfterValidator(_perfil_de_conta)]


class NovaConta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{2,59}$")
    nome: str = Field(min_length=3, max_length=120)
    perfil: PerfilDeConta


class AlteracaoConta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str | None = Field(default=None, min_length=3, max_length=120)
    perfil: PerfilDeConta | None = None
    ativo: bool | None = None


class ContaCriada(BaseModel):
    conta: ContaPainel
    senha_temporaria: str


class SenhaTemporaria(BaseModel):
    senha_temporaria: str


class SessaoAberta(BaseModel):
    token: str
    expira_em: datetime
    usuario: UsuarioLogado


class CredenciaisSegurado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cpf: str = Field(pattern=r"^\d{11}$")
    senha: str = Field(min_length=1, max_length=200)


class SeguradoLogado(BaseModel):
    """Só o nome: a tela da área logada não precisa de CPF nem de matrícula."""

    model_config = ConfigDict(from_attributes=True)

    nome: str


class SessaoSeguradoAberta(BaseModel):
    token: str
    expira_em: datetime
    segurado: SeguradoLogado


class MinhaSolicitacao(BaseModel):
    """Uma linha de "minhas solicitações": a etapa pública, nunca a situação interna."""

    protocolo: str
    servico_codigo: CodigoServico
    etapa: EtapaPublica
    criada_em: datetime
    atualizada_em: datetime


class NovaAvaliacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nota: Avaliacao
    comentario: str | None = Field(default=None, max_length=1000)

    @field_validator("comentario")
    @classmethod
    def _vazio_e_nada(cls, valor: str | None) -> str | None:
        return valor.strip() or None if valor is not None else None


class AvaliacaoDoAtendimento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nota: Avaliacao
    comentario: str | None
    criada_em: datetime


class MeuAndamento(AndamentoPublico):
    """O andamento do portal e, na área do segurado, a avaliação que a pessoa já deu."""

    avaliacao: AvaliacaoDoAtendimento | None = None


class EstadoNoIndice(BaseModel):
    situacao: SituacaoAcervo
    motivo: str | None = Field(description="Por que está pendente, quando está")
    paginas: int
    trechos: int
    suspenso: bool = Field(description="Tirado da busca pelo curador; o índice fica")
    fora_de_vigencia: bool = Field(
        description="Revogado ou com o fim da vigência passado, no manifesto: a busca o ignora"
    )
    na_fila: bool = Field(description="Há coleta ou indexação pedida e ainda não concluída")
    arquivo: str | None = Field(description="Nome do arquivo no volume; nenhum antes da coleta")
    coletado_em: datetime | None
    indexado_em: datetime | None


class DocumentoNoAcervo(BaseModel):
    documento: DocumentoAcervo
    estado: EstadoNoIndice
    pendente_na_curadoria: str | None = Field(
        description="Motivo registrado na curadoria; enquanto houver, o painel não atualiza"
    )
    recorte: bool = Field(description="Só um ato do extrato do Diário Oficial entra no índice")
    recebe_arquivo: bool = Field(description="Falso quando o documento vem da API do portal")


class EventoDoAcervo(BaseModel):
    acao: AcaoAcervo
    detalhe: str | None
    autor: str | None = Field(description="Nome de quem fez; nenhum quando foi o worker")
    em: datetime


class FichaDoAcervo(DocumentoNoAcervo):
    eventos: list[EventoDoAcervo] = Field(description="Do mais recente ao mais antigo")


class Suspensao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivo: str = Field(min_length=3, max_length=500)

    @field_validator("motivo", mode="before")
    @classmethod
    def _aparar(cls, valor: object) -> object:
        return valor.strip() if isinstance(valor, str) else valor


class PedidoDeAtualizacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    coletar: bool = Field(description="Baixar de novo da origem antes de indexar")
