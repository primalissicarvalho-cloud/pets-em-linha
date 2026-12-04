import math
import os
import random

import pygame

from rede_neural import RedeNeural

LARG_TELA = 1200
ALT_TELA = 600
BRANCO = (255, 255, 255)
PRETO = (25, 31, 38)
CINZA = (105, 112, 120)
VERMELHO = (220, 75, 75)
VERDE = (72, 166, 78)
AZUL = (92, 180, 232)
AMARELO = (255, 205, 92)
CIANO = (82, 199, 199)
LARANJA = (244, 154, 82)
ROXO = (142, 112, 176)

PASSARO_CODIGO_TIPO = 5
PEDRA_CODIGO_TIPO = 6
CAMINHO_CACHORRINHO = os.path.join(os.path.dirname(__file__), "assets", "cachorrinho.png")
_IMAGEM_CACHORRINHO = None
_SPRITES_CACHORRINHO = {}


def _carregar_cachorrinho():
    global _IMAGEM_CACHORRINHO
    if _IMAGEM_CACHORRINHO is None:
        imagem = pygame.image.load(CAMINHO_CACHORRINHO)
        if pygame.display.get_surface() is not None:
            imagem = imagem.convert_alpha()
        # Remove apenas as bordas totalmente transparentes da arte original.
        limites = imagem.get_bounding_rect(min_alpha=8)
        if limites.width and limites.height:
            imagem = imagem.subsurface(limites).copy()
        _IMAGEM_CACHORRINHO = imagem
    return _IMAGEM_CACHORRINHO


class CachorroObjeto:
    """Shih-tzu preto e branco, com animações e controles para modo manual e IA."""

    def __init__(self, idx=0, dna=None):
        self.idx = idx
        self.cor = (248, 247, 243)
        self.x = 160.0
        self.y = 0.0
        self.velocidade_y = 0.0
        self.estado = 0
        self.frame = 0
        self.timer_frame = 0.0
        self.largura = 100
        self.altura = 96
        self.abaixado = False
        self.fitness = 0.0
        self.resetar_fitness = False
        self.direcao = 1
        self.tempo_animacao = 0.0
        self.andando = False
        self.tempo_agachar = 0.0
        self.tempo_pulo = 0.0
        self.tempo_impacto = 0.0
        self._no_ar_anterior = False
        self.cerebro = RedeNeural()
        if dna is not None:
            self.cerebro.set_dna(dna)

    def resetar(self, x=None):
        if x is not None:
            self.x = x
        self.y = 0.0
        self.velocidade_y = 0.0
        self.estado = 0
        self.frame = 0
        self.abaixado = False
        self.andando = False
        self.tempo_animacao = 0.0
        self.tempo_agachar = 0.0
        self.tempo_pulo = 0.0
        self.tempo_impacto = 0.0
        self._no_ar_anterior = False

    def get_sprite_atual(self):
        altura = round(self.altura - 38 * self.tempo_agachar)
        largura = round(self.largura + 7 * self.tempo_agachar)
        return pygame.Rect(0, 0, largura, altura)

    def pular(self):
        if self.y <= 0.1 and self.estado != 3:
            self.estado = 1
            self.velocidade_y = 800.0

    def abaixar(self, ativo):
        if self.y <= 0.1:
            if ativo and not self.abaixado:
                self.tempo_agachar = 0.0
            self.abaixado = ativo

    def mover(self, dt, esquerda=False, direita=False):
        self.andando = bool(esquerda) != bool(direita)
        if esquerda:
            self.x -= 260.0 * dt
            self.direcao = -1
        elif direita:
            self.x += 260.0 * dt
            self.direcao = 1
        largura_atual = self.largura + (8 if self.abaixado else 0)
        self.x = max(12.0, min(LARG_TELA - largura_atual - 12.0, self.x))

    def atualizar_animacao(self, dt):
        self.tempo_animacao += dt
        no_ar = self.y > 0.1 or self.velocidade_y > 0
        if no_ar and not self._no_ar_anterior:
            self.tempo_pulo = 0.0
        elif no_ar:
            self.tempo_pulo += dt
        if self._no_ar_anterior and not no_ar:
            self.tempo_impacto = 0.14
        else:
            self.tempo_impacto = max(0.0, self.tempo_impacto - dt)
        self._no_ar_anterior = no_ar
        if self.abaixado:
            self.tempo_agachar = min(1.0, self.tempo_agachar + dt * 12.0)
        else:
            self.tempo_agachar = max(0.0, self.tempo_agachar - dt * 12.0)
        if self.andando and self.y <= 0.1:
            self.frame = int(self.tempo_animacao * 10) % 2

    def update(self, dt, velocidade, obstaculo=None):
        if self.estado == 3:
            self.x -= velocidade * 0.15
            return

        if obstaculo:
            entradas = [
                obstaculo.x - self.x,
                obstaculo.get_width(),
                obstaculo.get_height(),
                obstaculo.y if hasattr(obstaculo, "y") else 0,
                velocidade,
                self.y,
            ]
        else:
            entradas = [1000, 0, 0, 0, velocidade, self.y]
        saidas = self.cerebro.calcular_saida(entradas)

        if saidas[0] > 0.0:
            self.pular()
        if len(saidas) > 1:
            self.abaixar(saidas[1] > 0.0)

        if self.y > 0 or self.velocidade_y > 0:
            self.velocidade_y -= 1450.0 * dt
            self.y += self.velocidade_y * dt
            if self.y <= 0:
                self.y = 0
                self.velocidade_y = 0
                self.estado = 0

        self.andando = False
        self.atualizar_animacao(dt)
        self.fitness += 2.0 * dt

    def draw(self, screen, x_override=None):
        imagem_original = _carregar_cachorrinho()
        agachar = self.tempo_agachar
        largura = max(1, round(self.largura + 7 * agachar))
        altura = self.altura
        no_chao = self.y <= 0.1
        fase_corrida = math.sin(self.tempo_animacao * 18.0)
        alongamento = 0.0
        angulo = 0.0
        deslocamento = 0
        if agachar > 0.01:
            # Agacha o corpo de forma marcada e inclina o focinho para a frente.
            altura -= 38 * agachar
            angulo = -8.0 * agachar
        elif not no_chao:
            # Estica na subida e inclina para a frente na descida.
            intensidade = min(1.0, abs(self.velocidade_y) / 800.0)
            alongamento = 9.0 * intensidade
            angulo = 8.0 if self.velocidade_y > 0 else -7.0
        elif self.andando:
            # Passadas mais visíveis: balanço, leve inclinação e sobe-e-desce.
            alongamento = -13.0 * abs(fase_corrida)
            largura += round(5.0 * abs(fase_corrida))
            deslocamento = round(abs(fase_corrida) * 9.0 - 3.0)
            angulo = fase_corrida * 8.5

        if self.tempo_impacto > 0 and no_chao and not agachar:
            intensidade = self.tempo_impacto / 0.14
            alongamento -= 18.0 * intensidade
            deslocamento += round(3.0 * intensidade)
        altura = max(1, round(altura + alongamento))
        chave = (largura, altura, self.direcao < 0)
        sprite = _SPRITES_CACHORRINHO.get(chave)
        if sprite is None:
            sprite = pygame.transform.smoothscale(imagem_original, (largura, altura))
            if self.direcao < 0:
                sprite = pygame.transform.flip(sprite, True, False)
            _SPRITES_CACHORRINHO[chave] = sprite

        sprite_animado = pygame.transform.rotate(sprite, angulo) if angulo else sprite

        x = self.x if x_override is None else x_override
        limite_esquerdo = 8
        limite_direito = LARG_TELA - 8
        centro_x = max(limite_esquerdo + largura / 2, min(limite_direito - largura / 2, x + self.largura / 2))
        base_y = 500 - round(self.y) - deslocamento
        altura_sombra = max(2, round(7 - min(5, self.y * 0.02)))
        largura_sombra = max(20, round(62 - min(42, self.y * 0.16)))
        pygame.draw.ellipse(
            screen,
            (74, 122, 71),
            (round(centro_x - largura_sombra / 2), 499, largura_sombra, altura_sombra),
        )
        destino = sprite_animado.get_rect(midbottom=(round(centro_x), base_y))
        screen.blit(sprite_animado, destino)


DinoObjeto = CachorroObjeto


class ObstaculoObjeto:
    def __init__(self, x, tipo):
        self.x = float(x)
        self.tipo = tipo
        self.frame = 0
        self.timer_frame = 0.0
        self.y = random.choice([145, 205, 265]) if tipo == PASSARO_CODIGO_TIPO else 0

    def get_width(self):
        if self.tipo == PASSARO_CODIGO_TIPO:
            return 52
        if self.tipo == PEDRA_CODIGO_TIPO:
            return 38
        if self.tipo == 1:
            return 44
        if self.tipo == 2:
            return 68
        return 34

    def get_height(self):
        if self.tipo == PASSARO_CODIGO_TIPO:
            return 32
        if self.tipo == PEDRA_CODIGO_TIPO:
            return 30
        if self.tipo in (1, 2):
            return 82 if self.tipo == 1 else 112
        return 62

    def update(self, dt, velocidade):
        self.x -= velocidade
        self.timer_frame += dt
        if self.tipo == PASSARO_CODIGO_TIPO and self.timer_frame >= 0.16:
            self.frame = (self.frame + 1) % 2
            self.timer_frame = 0

    def draw(self, screen):
        x = int(self.x)
        if self.tipo == PASSARO_CODIGO_TIPO:
            cy = int(500 - self.y)
            pygame.draw.ellipse(screen, PRETO, (x + 8, cy - 22, 38, 22))
            pygame.draw.rect(screen, PRETO, (x + 38, cy - 18, 14, 7))
            wing_y = cy - 18 if self.frame else cy - 28
            pygame.draw.polygon(screen, (75, 82, 92), [(x + 16, cy - 16), (x + 28, wing_y), (x + 36, cy - 16)])
            pygame.draw.rect(screen, AMARELO, (x + 48, cy - 17, 8, 4))
            return
        if self.tipo == PEDRA_CODIGO_TIPO:
            pygame.draw.polygon(screen, (142, 147, 145), [(x, 500), (x + 7, 482), (x + 22, 470), (x + 38, 483), (x + 38, 500)])
            pygame.draw.line(screen, (95, 102, 103), (x + 22, 478), (x + 28, 492), 2)
            return
        w, h = self.get_width(), self.get_height()
        base = 500
        pygame.draw.rect(screen, (42, 145, 65), (x + w // 2 - 7, base - h, 14, h))
        pygame.draw.ellipse(screen, (52, 160, 74), (x + w // 2 - 16, base - h + 10, 32, 22))
        if w >= 44:
            pygame.draw.rect(screen, (42, 145, 65), (x + 2, base - h + 22, 11, h - 22))
            pygame.draw.rect(screen, (42, 145, 65), (x + w - 13, base - h + 35, 11, h - 35))


class TiroObjeto:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.raio = 10
        self.ativo = True

    def update(self, dt):
        self.x += 720.0 * dt
        if self.x > LARG_TELA + self.raio:
            self.ativo = False

    def draw(self, screen):
        cx, cy = int(self.x), int(self.y)
        pygame.draw.circle(screen, (255, 235, 126), (cx, cy), self.raio + 4)
        pygame.draw.circle(screen, (255, 160, 62), (cx, cy), self.raio)
        pygame.draw.circle(screen, (255, 255, 220), (cx - 3, cy - 3), 4)


class ChaoObjeto:
    def __init__(self, x):
        self.x = float(x)
        self.y = 25.0
        self.sprite = pygame.Surface((60, 18), pygame.SRCALPHA)

    def update(self, velocidade):
        self.x -= velocidade

    def draw(self, screen):
        pygame.draw.rect(screen, (84, 152, 67), (int(self.x), 500, 60, 12))
        for i in range(0, 60, 12):
            pygame.draw.line(screen, (47, 119, 61), (int(self.x) + i, 500), (int(self.x) + i + 5, 495), 2)


class MontanhaObjeto:
    def __init__(self, idx, x):
        self.x = float(x)
        self.y = 90.0
        self.idx = idx

    def update(self, velocidade, fator):
        self.x -= velocidade * fator

    def draw(self, screen):
        x = int(self.x)
        pygame.draw.polygon(screen, (174, 199, 196), [(x, 500), (x + 140, 330), (x + 300, 500)])
        pygame.draw.polygon(screen, (210, 220, 210), [(x + 90, 500), (x + 230, 360), (x + 380, 500)])


class NuvemObjeto:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)

    def update(self, velocidade):
        self.x -= velocidade * 0.12

    def draw(self, screen):
        x = int(self.x)
        y = int(500 - self.y)
        pygame.draw.ellipse(screen, (245, 250, 252), (x, y - 10, 34, 20))
        pygame.draw.ellipse(screen, (245, 250, 252), (x + 20, y - 18, 42, 28))
        pygame.draw.ellipse(screen, (245, 250, 252), (x + 52, y - 8, 30, 18))


def verificar_colisao(dino, obs):
    ground = 500
    sprite = dino.get_sprite_atual()
    altura = sprite.height
    dw = sprite.width
    dx = dino.x + (dino.largura - dw) / 2 + 8
    dy = ground - dino.y - altura
    dh = altura
    if obs.tipo == PASSARO_CODIGO_TIPO:
        ox = obs.x + 6
        oy = ground - obs.y - obs.get_height()
        ow = obs.get_width() - 8
        oh = obs.get_height() - 5
    else:
        ox = obs.x + 3
        oy = ground - obs.get_height()
        ow = obs.get_width() - 6
        oh = obs.get_height()
    dino_rect = pygame.Rect(dx, dy + 3, dw - 16, dh - 5)
    obs_rect = pygame.Rect(ox, oy + 2, ow, oh - 3)
    return dino_rect.colliderect(obs_rect)
