"""Folha A4 no padrão dos formulários do MTPrev: cabeçalho com o endereço do órgão, título em
caixa alta, campos rotulados com o preenchimento em letra de forma e o rodapé. Toda folha leva a
marca d'água de documento fictício: o desenho imita o formulário, o conteúdo é de simulação."""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

DPI = 150
A4 = (1240, 1754)
MARGEM = 90
LARGURA = A4[0] - 2 * MARGEM
PRETO = (20, 20, 20)
TINTA = (24, 44, 112)
_FONTES = Path("/usr/share/fonts/truetype/dejavu")

ORGAO = "Mato Grosso Previdência"
ENDERECO = (
    "Av. Dr. Hélio Ribeiro, 487 • Edifício Concorde • Residencial Paiaguás • CEP 78048-250 • "
    "Cuiabá-MT"
)
CONTATO = "Tel: +55 65 3363 5300 • www.mtprev.mt.gov.br"
MARCA_DAGUA = "DOCUMENTO FICTÍCIO · SIMULAÇÃO"


def _fonte(tamanho: int, *, negrito: bool = False, serifa: bool = False) -> ImageFont.FreeTypeFont:
    familia = "DejaVuSerif" if serifa else "DejaVuSans"
    return ImageFont.truetype(str(_FONTES / f"{familia}{'-Bold' if negrito else ''}.ttf"), tamanho)


class Folha:
    def __init__(self) -> None:
        self.imagem = Image.new("RGB", A4, "white")
        self._d = ImageDraw.Draw(self.imagem)
        self.y = 70

    def _centro(self, texto: str, fonte: ImageFont.FreeTypeFont, cor: tuple[int, int, int]) -> None:
        largura = self._d.textlength(texto, font=fonte)
        self._d.text(((A4[0] - largura) / 2, self.y), texto, font=fonte, fill=cor)
        self.y += int(fonte.size * 1.35)

    def cabecalho(self, *setores: str) -> None:
        """`setores`: a diretoria e a coordenadoria que alguns formulários trazem sob o nome."""
        self._centro(ORGAO, _fonte(30, negrito=True, serifa=True), PRETO)
        for setor in setores:
            self._centro(setor, _fonte(16, negrito=True), PRETO)
        self._centro(ENDERECO, _fonte(15), PRETO)
        self._centro(CONTATO, _fonte(15), PRETO)
        self.y += 6
        self._d.line((MARGEM, self.y, A4[0] - MARGEM, self.y), fill=PRETO, width=2)
        self.y += 30

    def titulo(self, *linhas: str) -> None:
        for linha in linhas:
            self._centro(linha, _fonte(25, negrito=True), PRETO)
        self.y += 14

    def texto(self, texto: str, *, negrito: bool = False, tamanho: int = 19) -> None:
        fonte = _fonte(tamanho, negrito=negrito)
        for linha in self._quebrar(texto, fonte, LARGURA):
            self._d.text((MARGEM, self.y), linha, font=fonte, fill=PRETO)
            self.y += int(tamanho * 1.5)

    def preenchido(self, texto: str) -> None:
        """Texto escrito pela pessoa: em tinta, entre as linhas do formulário."""
        fonte = _fonte(20)
        for linha in self._quebrar(texto.upper(), fonte, LARGURA):
            self._d.text((MARGEM + 4, self.y), linha, font=fonte, fill=TINTA)
            self.y += 30
            self._d.line((MARGEM, self.y - 4, A4[0] - MARGEM, self.y - 4), fill=PRETO, width=1)
        self.y += 10

    def campos(self, *pares: tuple[str, str]) -> None:
        """Uma linha de campos, com a largura repartida pelo tamanho de cada rótulo e valor."""
        rotulo, valor = _fonte(17, negrito=True), _fonte(20)
        pesos = [len(r) + max(len(v), 8) for r, v in pares]
        x = float(MARGEM)
        for (nome, conteudo), peso in zip(pares, pesos, strict=True):
            fim = x + LARGURA * peso / sum(pesos)
            self._d.text((x, self.y + 4), nome, font=rotulo, fill=PRETO)
            inicio = x + self._d.textlength(nome, font=rotulo) + 8
            self._d.line((inicio, self.y + 27, fim - 14, self.y + 27), fill=PRETO, width=1)
            self._d.text((inicio + 4, self.y), conteudo.upper(), font=valor, fill=TINTA)
            x = fim
        self.y += 44

    def opcoes(self, *opcoes: tuple[str, bool]) -> None:
        fonte, x = _fonte(18), float(MARGEM)
        for nome, marcada in opcoes:
            caixa = f"( {'X' if marcada else ' '} ) "
            self._d.text((x, self.y), caixa, font=fonte, fill=TINTA if marcada else PRETO)
            x += self._d.textlength(caixa, font=fonte)
            self._d.text((x, self.y), nome, font=fonte, fill=PRETO)
            x += self._d.textlength(nome, font=fonte) + 40
        self.y += 38

    def espaco(self, pixels: int = 18) -> None:
        self.y += pixels

    def assinatura(self, local_e_data: str, nome: str, papel: str) -> None:
        self.texto(local_e_data)
        self.y += 60
        cursiva = _fonte(28, serifa=True)
        largura = self._d.textlength(nome.title(), font=cursiva)
        self._d.text(((A4[0] - largura) / 2, self.y - 38), nome.title(), font=cursiva, fill=TINTA)
        self._d.line((A4[0] / 2 - 260, self.y, A4[0] / 2 + 260, self.y), fill=PRETO, width=1)
        self.y += 8
        self._centro(papel, _fonte(16), PRETO)

    def concluir(self) -> Image.Image:
        """Rodapé e marca d'água."""
        self.y = A4[1] - 110
        self._d.line((MARGEM, self.y, A4[0] - MARGEM, self.y), fill=PRETO, width=1)
        self.y += 12
        self._centro(ORGAO.upper(), _fonte(16, negrito=True), PRETO)
        self._centro(ENDERECO, _fonte(14), PRETO)
        marca = Image.new("RGBA", A4, (255, 255, 255, 0))
        desenho = ImageDraw.Draw(marca)
        fonte = _fonte(50, negrito=True)
        largura = desenho.textlength(MARCA_DAGUA, font=fonte)
        desenho.text(
            ((A4[0] - largura) / 2, A4[1] / 2), MARCA_DAGUA, font=fonte, fill=(200, 30, 30, 60)
        )
        marca = marca.rotate(35, center=(A4[0] / 2, A4[1] / 2 + 30))
        return Image.alpha_composite(self.imagem.convert("RGBA"), marca).convert("RGB")

    def _quebrar(self, texto: str, fonte: ImageFont.FreeTypeFont, largura: int) -> list[str]:
        linhas: list[str] = []
        for paragrafo in texto.split("\n"):
            atual = ""
            for palavra in paragrafo.split():
                tentativa = f"{atual} {palavra}".strip()
                if self._d.textlength(tentativa, font=fonte) > largura and atual:
                    linhas.append(atual)
                    atual = palavra
                else:
                    atual = tentativa
            linhas.append(atual)
        return linhas


def digitalizada(folha: Image.Image, rng: random.Random) -> Image.Image:
    """Como sai do scanner: cinza, um pouco torta e sem nitidez."""
    angulo = rng.uniform(-0.8, 0.8)
    cinza = folha.convert("L").rotate(angulo, expand=False, fillcolor=255)
    return cinza.filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: min(255, v + 8))


def fotografada(folha: Image.Image, rng: random.Random) -> Image.Image:
    """Como a foto do celular: fundo de mesa, inclinada, luz amarelada e menor."""
    angulo = rng.uniform(-3.0, 3.0)
    fundo = Image.new("RGB", (A4[0] + 160, A4[1] + 160), (128, 104, 78))
    fundo.paste(folha, (80, 80))
    foto = fundo.rotate(angulo, fillcolor=(110, 90, 66)).filter(ImageFilter.GaussianBlur(0.9))
    amarelada = Image.blend(foto, Image.new("RGB", foto.size, (255, 236, 200)), 0.12)
    return amarelada.resize((amarelada.width * 3 // 4, amarelada.height * 3 // 4))
