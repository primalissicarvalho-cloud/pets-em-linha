import json
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pickle
import random
import sys

import numpy as np
import pygame

from jogo import (
    AZUL,
    BRANCO,
    CINZA,
    LARG_TELA,
    PRETO,
    VERDE,
    AMARELO,
    CachorroObjeto,
    DinoObjeto,
    ChaoObjeto,
    MontanhaObjeto,
    NuvemObjeto,
    ObstaculoObjeto,
    PASSARO_CODIGO_TIPO,
    TiroObjeto,
    verificar_colisao,
)
from rede_neural import mutar_dna

LARG_JANELA = 1200
ALT_JANELA = 600
DINO_X = 160
POPULACAO_INICIAL = 80
ARQUIVO_RECORDE = "recorde.json"
ARQUIVO_REDE = "melhor_rede.dat"


class AudioRetro:
    def __init__(self):
        self.ativo = True
        self.som_pulo = None
        self.som_morte = None
        self.som_ponto = None
        try:
            pygame.mixer.init(44100, -16, 2, 512)
            self.som_pulo = self._criar_tom([420, 620], 0.10)
            self.som_ponto = self._criar_tom([660, 880], 0.07)
            self.som_morte = self._criar_tom([220, 110], 0.32)
            self.musica = self._criar_musica()
        except pygame.error:
            self.ativo = False

    def _criar_tom(self, frequencias, duracao):
        amostras = int(44100 * duracao)
        arr = np.zeros(amostras, dtype=np.int16)
        etapa = duracao / max(1, len(frequencias))
        for i in range(amostras):
            faixa = min(len(frequencias) - 1, int(i / 44100 / etapa))
            freq = frequencias[faixa]
            envelope = 1.0 - (i / amostras)
            arr[i] = int(7000 * envelope * np.sin(2 * np.pi * freq * i / 44100))
        return pygame.sndarray.make_sound(np.column_stack((arr, arr)))

    def _criar_musica(self):
        notas = [262, 330, 392, 330, 294, 349, 440, 349]
        duracao_nota = 0.12
        partes = []
        for freq in notas:
            n = int(44100 * duracao_nota)
            onda = (np.sin(2 * np.pi * freq * np.arange(n) / 44100) * 1200).astype(np.int16)
            partes.append(onda)
        return pygame.sndarray.make_sound(np.column_stack((np.concatenate(partes).repeat(2), np.concatenate(partes).repeat(2))))

    def alternar(self):
        self.ativo = not self.ativo
        if not self.ativo:
            pygame.mixer.stop()
        elif self.musica:
            self.musica.play(-1)

    def iniciar_musica(self):
        if self.ativo and self.musica:
            self.musica.play(-1)

    def tocar(self, nome):
        if not self.ativo:
            return
        som = getattr(self, f"som_{nome}", None)
        if som:
            som.play()


def carregar_recorde():
    try:
        with open(ARQUIVO_RECORDE, "r", encoding="utf-8") as f:
            return int(json.load(f).get("recorde", 0))
    except Exception:
        return 0


def salvar_recorde(valor):
    try:
        with open(ARQUIVO_RECORDE, "w", encoding="utf-8") as f:
            json.dump({"recorde": int(valor)}, f)
    except Exception:
        pass


def criar_fonte(tamanho, negrito=False):
    return pygame.font.SysFont("Courier New", tamanho, bold=negrito)


def desenhar_texto(surface, fonte, texto, x, y, cor=PRETO, centro=False):
    imagem = fonte.render(str(texto), True, cor)
    rect = imagem.get_rect()
    rect.topleft = (x, y)
    if centro:
        rect.center = (x, y)
    surface.blit(imagem, rect)


def botao(surface, rect, texto, fonte, cor=(54, 117, 78), texto_cor=BRANCO):
    pygame.draw.rect(surface, cor, rect, border_radius=10)
    pygame.draw.rect(surface, (35, 78, 56), rect, 3, border_radius=10)
    desenhar_texto(surface, fonte, texto, rect.centerx, rect.centery, texto_cor, True)


def tipo_obstaculo(modo_ia):
    tipo = random.choices([0, 1, 2, 5, 6], [34, 18, 18, 18, 12])[0]
    if modo_ia and random.random() < 0.08:
        tipo = 6
    return tipo


def mapa_logico(pos_mouse):
    mx, my = pos_mouse
    escala_x = LARG_JANELA / pygame.display.get_surface().get_width()
    escala_y = ALT_JANELA / pygame.display.get_surface().get_height()
    return int(mx * escala_x), int(my * escala_y)


def main():
    pygame.init()
    window = pygame.display.set_mode((LARG_JANELA, ALT_JANELA), pygame.RESIZABLE)
    pygame.display.set_caption("Pup Run - Pixel Adventure")
    clock = pygame.time.Clock()

    logical = pygame.Surface((LARG_JANELA, ALT_JANELA))
    fonte_titulo = criar_fonte(58, True)
    fonte_grande = criar_fonte(34, True)
    fonte_media = criar_fonte(22, True)
    fonte_pequena = criar_fonte(16)

    audio = AudioRetro()
    audio.iniciar_musica()

    estado = "menu"
    modo_ia = False
    pausado = False
    audio.ativo = True

    velocidade = 5.5
    pontuacao = 0
    recorde = carregar_recorde()
    geracao = 1
    taxa_mutacao = 63.0
    populacao = POPULACAO_INICIAL

    nuvens = [NuvemObjeto(random.randint(40, 1180), random.randint(290, 420)) for _ in range(10)]
    montanhas = [MontanhaObjeto(i, i * 380) for i in range(5)]
    chaos = [ChaoObjeto(i * 60) for i in range(22)]
    obstaculos = []
    tiros = []

    cachorros = [CachorroObjeto(i) for i in range(populacao)]
    jogador = cachorros[0]

    if os.path.exists(ARQUIVO_REDE):
        try:
            with open(ARQUIVO_REDE, "rb") as f:
                dna = pickle.load(f)
            cachorros[0].cerebro.set_dna(dna)
            for d in cachorros[1:]:
                d.cerebro.set_dna(mutar_dna(dna, taxa_mutacao))
        except Exception as exc:
            print("Erro ao carregar rede:", exc)

    def reiniciar_partida():
        nonlocal velocidade, pontuacao, obstaculos, tiros
        velocidade = 5.5
        pontuacao = 0
        obstaculos = [ObstaculoObjeto(980, tipo_obstaculo(modo_ia))]
        tiros = []
        for i, d in enumerate(cachorros):
            d.resetar()
            d.x = 160 if not modo_ia else 160 + random.randint(-25, 25)
            d.fitness = 0.0
            d.estado = 0

    def tentar_pular():
        if estado == "jogando" and not modo_ia:
            if jogador.y <= 0.1 and jogador.estado != 3:
                jogador.pular()
                audio.tocar("pulo")

    def proximo_obstaculo():
        frente = [o for o in obstaculos if o.x + o.get_width() >= 145]
        return min(frente, key=lambda o: o.x) if frente else None

    def criar_novo_obstaculo():
        ultimo = obstaculos[-1] if obstaculos else None
        minimo = max(280, 520 - int(pontuacao * 1.2))
        novo_x = 980 if not ultimo else ultimo.x + ultimo.get_width() + random.randint(minimo, minimo + 260)
        obstaculos.append(ObstaculoObjeto(novo_x, tipo_obstaculo(modo_ia)))

    reiniciar_partida()

    while True:
        dt = min(clock.tick(60) / 1000.0, 0.033)

        jump_requested = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

            if event.type == pygame.KEYDOWN:
                if estado == "jogando" and not modo_ia:
                    if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                        jump_requested = True

                if event.key == pygame.K_ESCAPE:
                    if estado == "jogando":
                        estado = "pausado"
                    elif estado == "pausado":
                        estado = "jogando"
                    elif estado in ("gameover", "menu"):
                        estado = "menu"
                elif event.key == pygame.K_p and estado == "jogando":
                    estado = "pausado"
                elif event.key in (pygame.K_m, pygame.K_t):
                    modo_ia = event.key == pygame.K_t
                    reiniciar_partida()
                elif event.key == pygame.K_j:
                    modo_ia = False
                    reiniciar_partida()
                    estado = "jogando"
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and estado in ("menu", "gameover"):
                    reiniciar_partida()
                    estado = "jogando"
                elif event.key == pygame.K_a and estado == "menu":
                    modo_ia = True
                    reiniciar_partida()
                    estado = "jogando"

            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = mapa_logico(event.pos)

                if 1125 <= mx <= 1175 and 12 <= my <= 62:
                    audio.alternar()
                elif estado == "jogando" and not modo_ia and pygame.Rect(1050, 530, 120, 48).collidepoint(mx, my):
                    jump_requested = True
                elif estado == "menu":
                    if pygame.Rect(445, 330, 310, 68).collidepoint(mx, my):
                        modo_ia = False
                        reiniciar_partida()
                        estado = "jogando"
                    elif pygame.Rect(445, 410, 310, 68).collidepoint(mx, my):
                        modo_ia = True
                        reiniciar_partida()
                        estado = "jogando"
                elif estado == "gameover":
                    if pygame.Rect(445, 390, 310, 68).collidepoint(mx, my):
                        reiniciar_partida()
                        estado = "jogando"
                elif estado == "pausado":
                    if pygame.Rect(445, 330, 310, 68).collidepoint(mx, my):
                        estado = "jogando"

        teclas = pygame.key.get_pressed()

        if estado == "jogando":
            if modo_ia:
                alvo = proximo_obstaculo()
                vivos = 0
                melhor = cachorros[0]
                for d in cachorros:
                    d.update(dt, velocidade, alvo)
                    if d.estado != 3:
                        for ob in obstaculos:
                            if verificar_colisao(d, ob):
                                d.estado = 3
                                break
                    if d.estado == 3:
                        continue
                    vivos += 1
                    if d.fitness > melhor.fitness:
                        melhor = d

                if vivos == 0:
                    fitnesses = [d.fitness for d in cachorros]
                    melhor_dna = cachorros[int(np.argmax(fitnesses))].cerebro.get_dna()
                    if pontuacao > recorde:
                        recorde = pontuacao
                        salvar_recorde(recorde)
                        with open(ARQUIVO_REDE, "wb") as f:
                            pickle.dump(melhor_dna, f)
                    for i, d in enumerate(cachorros):
                        d.cerebro.set_dna(melhor_dna if i == 0 else mutar_dna(melhor_dna, taxa_mutacao))
                    geracao += 1
                    taxa_mutacao = max(10.0, taxa_mutacao * 0.99)
                    reiniciar_partida()
            else:
                jogador.resetar_fitness = True
                teclas = pygame.key.get_pressed()
                pulando = jump_requested or teclas[pygame.K_SPACE] or teclas[pygame.K_UP] or teclas[pygame.K_w]

                mouse_ativo = pygame.mouse.get_pressed()[0]
                mx, my = mapa_logico(pygame.mouse.get_pos())
                abaixando = (teclas[pygame.K_DOWN] or teclas[pygame.K_s] or
                             (mouse_ativo and pygame.Rect(30, 530, 120, 48).collidepoint(mx, my)))

                if pulando:
                    if jogador.y <= 0.1:
                        jogador.pular()
                        tiros.append(
                            TiroObjeto(
                                jogador.x + jogador.largura - 4,
                                500 - jogador.y - jogador.altura * 0.55,
                            )
                        )
                        audio.tocar("pulo")
                jogador.abaixar(abaixando)

                if jogador.y > 0:
                    jogador.velocidade_y -= 31.0 * dt
                    jogador.y += jogador.velocidade_y
                    if jogador.y <= 0:
                        jogador.y = 0
                        jogador.velocidade_y = 0
                        jogador.estado = 0
                jogador.timer_frame += dt
                if jogador.timer_frame >= 0.09:
                    jogador.frame = (jogador.frame + 1) % 2
                    jogador.timer_frame = 0

                for ob in obstaculos:
                    if verificar_colisao(jogador, ob):
                        jogador.estado = 3
                        audio.tocar("morte")
                        pontuacao = pontuacao
                        if pontuacao > recorde:
                            recorde = pontuacao
                            salvar_recorde(recorde)
                        estado = "gameover"
                        break

                for tiro in tiros:
                    tiro.update(dt)
                    tiro_rect = pygame.Rect(
                        tiro.x - tiro.raio,
                        tiro.y - tiro.raio,
                        tiro.raio * 2,
                        tiro.raio * 2,
                    )
                    for ob in obstaculos:
                        altura = ob.get_height()
                        topo = (
                            500 - ob.y - altura
                            if ob.tipo == PASSARO_CODIGO_TIPO
                            else 500 - altura
                        )
                        obstaculo_rect = pygame.Rect(
                            ob.x, topo, ob.get_width(), altura
                        )
                        if tiro_rect.colliderect(obstaculo_rect):
                            ob.x = -100
                            tiro.ativo = False
                            audio.tocar("ponto")
                            break
                tiros = [tiro for tiro in tiros if tiro.ativo]

            pontuacao += velocidade * dt
            velocidade = min(13.5, 5.5 + pontuacao / 260.0)

            obstaculos = [o for o in obstaculos if o.x + o.get_width() > -30]
            if len(obstaculos) < 4:
                criar_novo_obstaculo()

            for o in obstaculos:
                o.update(dt, velocidade)
            for n in nuvens:
                n.update(velocidade)
                if n.x < -80:
                    n.x = random.randint(1180, 1450)
                    n.y = random.randint(300, 420)
            for c in chaos:
                c.update(velocidade)
                if c.x < -60:
                    c.x += 1320
            for m in montanhas:
                m.update(velocidade, 0.12)
                if m.x < -380:
                    m.x += 1900

        logical.fill((120, 190, 228))

        pygame.draw.rect(logical, (248, 232, 169), (0, 420, LARG_TELA, 80))
        for m in montanhas:
            m.draw(logical)
        for n in nuvens:
            n.draw(logical)

        pygame.draw.rect(logical, (88, 153, 72), (0, 500, LARG_TELA, 100))
        pygame.draw.rect(logical, (57, 123, 62), (0, 500, LARG_TELA, 8))
        pygame.draw.rect(logical, (122, 177, 89), (0, 508, LARG_TELA, 92))
        for c in chaos:
            c.draw(logical)

        for o in obstaculos:
            o.draw(logical)

        for tiro in tiros:
            tiro.draw(logical)

        if modo_ia:
            for d in cachorros:
                d.draw(logical)
        else:
            jogador.draw(logical)

        pygame.draw.rect(logical, (238, 246, 247), (0, 0, LARG_TELA, 68))
        desenhar_texto(logical, fonte_media, f"DISTÂNCIA  {int(pontuacao):05d}", 20, 18, PRETO)
        desenhar_texto(logical, fonte_media, f"RECORDE  {int(recorde):05d}", 260, 18, (62, 92, 75))

        if modo_ia:
            vivos = sum(d.estado != 3 for d in cachorros)
            desenhar_texto(logical, fonte_pequena, f"MODO IA  GERAÇÃO {geracao}", 720, 20, (43, 94, 137))
            desenhar_texto(logical, fonte_pequena, f"VIVOS {vivos}/{populacao}  MUTAÇÃO {taxa_mutacao:.1f}%", 720, 42, PRETO)
        else:
            desenhar_texto(logical, fonte_pequena, "MODO MANUAL", 720, 20, (43, 94, 137))
            desenhar_texto(logical, fonte_pequena, "ESPAÇO / ↑ / TOUCH", 720, 42, PRETO)

        pygame.draw.rect(logical, (35, 92, 76), (1125, 12, 50, 44), border_radius=8)
        desenhar_texto(logical, fonte_media, "♪" if audio.ativo else "×", 1150, 34, BRANCO, True)

        if estado == "menu":
            pygame.draw.rect(logical, (255, 255, 255, 220), (250, 120, 700, 390), border_radius=18)
            pygame.draw.rect(logical, (57, 94, 74), (250, 120, 700, 390), 4, border_radius=18)
            desenhar_texto(logical, fonte_titulo, "PUP RUN", 600, 190, (42, 96, 70), True)
            desenhar_texto(logical, fonte_media, "PIXEL ADVENTURE", 600, 250, (90, 145, 120), True)
            botao(logical, pygame.Rect(445, 330, 310, 68), "JOGAR", fonte_grande)
            botao(logical, pygame.Rect(445, 410, 310, 68), "MODO IA", fonte_grande, (70, 125, 170))

        elif estado == "gameover":
            pygame.draw.rect(logical, (20, 30, 38, 205), (0, 68, LARG_TELA, 532))
            desenhar_texto(logical, fonte_titulo, "GAME OVER", 600, 210, BRANCO, True)
            desenhar_texto(logical, fonte_grande, f"Pontuação: {int(pontuacao)}", 600, 300, AMARELO, True)
            desenhar_texto(logical, fonte_media, f"Recorde: {recorde}", 600, 345, BRANCO, True)
            botao(logical, pygame.Rect(445, 390, 310, 68), "JOGAR NOVAMENTE", fonte_media)

        elif estado == "pausado":
            pygame.draw.rect(logical, (20, 30, 38, 205), (0, 68, LARG_TELA, 532))
            desenhar_texto(logical, fonte_titulo, "PAUSADO", 600, 210, BRANCO, True)
            botao(logical, pygame.Rect(445, 330, 310, 68), "CONTINUAR", fonte_grande)

        if estado == "jogando" and not modo_ia:
            # Indicadores grandes de toque na parte inferior
            pygame.draw.rect(logical, (255, 255, 255, 150), (30, 530, 120, 48), border_radius=12)
            desenhar_texto(logical, fonte_pequena, "ABAIXAR", 90, 554, PRETO, True)
            pygame.draw.rect(logical, (255, 255, 255, 150), (1050, 530, 120, 48), border_radius=12)
            desenhar_texto(logical, fonte_pequena, "PULAR", 1110, 554, PRETO, True)

        scaled = pygame.transform.smoothscale(logical, window.get_size())
        window.blit(scaled, (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    main()
