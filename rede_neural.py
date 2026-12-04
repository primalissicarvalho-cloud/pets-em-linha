import numpy as np
import random

class RedeNeural:
    """
    Classe didática que representa o Cérebro (Rede Neural) do Dinossauro.
    É uma rede Perceptron Multicamadas (MLP) com:
    - Camada de Entrada: 6 neurônios (sensores de distância, tamanho, velocidade, etc.) + 1 Viés (Bias)
    - Camada Escondida: 6 neurônios + 1 Viés (Bias)
    - Camada de Saída: 3 neurônios (ações: Pular, Abaixar, Voar de Avião)
    """
    def __init__(self, qtd_entrada=6, qtd_escondida=6, qtd_saida=3):
        self.qtd_entrada = qtd_entrada
        self.qtd_escondida = qtd_escondida
        self.qtd_saida = qtd_saida
        
        # Inicializando os pesos de forma aleatória entre -1.0 e 1.0.
        # pesos_escondida mapeia da entrada (com bias) para a camada escondida.
        # Tamanho: (qtd_escondida, qtd_entrada + 1) -> 6 linhas por 7 colunas.
        self.pesos_escondida = np.random.uniform(-1.0, 1.0, (qtd_escondida, qtd_entrada + 1))
        
        # pesos_saida mapeia da camada escondida (com bias) para a camada de saída.
        # Tamanho: (qtd_saida, qtd_escondida + 1) -> 3 linhas por 7 colunas.
        self.pesos_saida = np.random.uniform(-1.0, 1.0, (qtd_saida, qtd_escondida + 1))

    def relu(self, x):
        """
        Função de ativação ReLU (Rectified Linear Unit).
        Retorna 0 se o valor for negativo, ou o próprio valor se for positivo.
        f(x) = max(0, x)
        """
        return np.maximum(0.0, x)

    def calcular_saida(self, entradas):
        """
        Feedforward: Processa os sensores de entrada e calcula as ações de saída.
        """
        # 1. Adicionamos o Bias (valor constante 1.0) no final do vetor de entrada.
        # O bias serve para deslocar a curva de ativação, dando mais flexibilidade à rede.
        entradas_com_bias = np.append(entradas, 1.0)
        
        # 2. Multiplicação dos pesos pela entrada (Produto Escalar) para a Camada Escondida:
        # soma = (Entradas * Pesos)
        soma_escondida = np.dot(self.pesos_escondida, entradas_com_bias)
        # Aplicamos a função de ativação ReLU
        saida_escondida = self.relu(soma_escondida)
        
        # 3. Adicionamos o Bias (valor constante 1.0) para alimentar a camada de saída.
        saida_escondida_com_bias = np.append(saida_escondida, 1.0)
        
        # 4. Multiplicação dos pesos pela saída da camada escondida para a Camada de Saída:
        soma_saida = np.dot(self.pesos_saida, saida_escondida_com_bias)
        # Aplicamos ReLU para a saída final
        saida_final = self.relu(soma_saida)
        
        return saida_final

    def get_dna(self):
        """
        Extrai o DNA (todos os pesos da rede neural) em um único vetor 1D plano (Cromossomo).
        Facilita a aplicação de mutações e cruzamentos (Algoritmo Genético).
        """
        return np.concatenate([self.pesos_escondida.flatten(), self.pesos_saida.flatten()])

    def set_dna(self, dna):
        """
        Reconstrói os pesos da rede neural a partir de um vetor 1D de DNA.
        """
        tamanho_escondida = self.pesos_escondida.size
        
        pesos_escondida_flat = dna[:tamanho_escondida]
        pesos_saida_flat = dna[tamanho_escondida:]
        
        self.pesos_escondida = pesos_escondida_flat.reshape(self.pesos_escondida.shape)
        self.pesos_saida = pesos_saida_flat.reshape(self.pesos_saida.shape)


def mutar_dna(dna, range_mutacao):
    """
    Aplica mutações aleatórias em um cromossomo (DNA) de acordo com o algoritmo original em C.
    Escolhe uma quantidade de pesos para modificar e aplica uma das três mutações:
    1. Novo valor aleatório.
    2. Multiplicação por um fator aleatório (de 0.5 a 1.5).
    3. Soma de um pequeno valor aleatório.
    """
    mutado = dna.copy()
    tamanho = len(dna)
    
    # Determina quantas posições sofrerão mutação nesta rodada
    qtd_mutacoes = random.randint(1, int(range_mutacao))
    
    for _ in range(qtd_mutacoes):
        indice = random.randint(0, tamanho - 1)
        tipo_mutacao = random.randint(0, 2)
        
        if tipo_mutacao == 0:
            # Substitui por um valor totalmente novo entre -1.0 e 1.0
            mutado[indice] = random.uniform(-1.0, 1.0)
        elif tipo_mutacao == 1:
            # Multiplica por um valor entre 0.5 e 1.5
            fator = random.uniform(0.5, 1.5)
            mutado[indice] *= fator
        elif tipo_mutacao == 2:
            # Soma um pequeno valor de ruído entre -0.1 e 0.1
            ruido = random.uniform(-0.1, 0.1)
            mutado[indice] += ruido
            
    return mutado
