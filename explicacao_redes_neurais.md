# Guia Didático: Entendendo Redes Neurais com o Google Dino IA

Este documento foi criado para ajudar você a explicar os conceitos de **Redes Neurais Artificiais (RNA)** e **Algoritmos Genéticos (AG)** para os seus alunos, utilizando o jogo do Dinossauro como exemplo prático e visual.

---

## 1. O Problema
Antes de programar, o aluno deve entender o problema:
* O jogo tem obstáculos que vêm em direção ao dinossauro em velocidade crescente.
* Para sobreviver, o dinossauro precisa tomar três decisões: **Pular**, **Abaixar** ou **Voar de Avião**.
* Como ensinar um computador a fazer isso sem programar regras fixas (como "se o obstáculo estiver perto, pule")? A resposta é **Redes Neurais com Aprendizado por Evolução**.

---

## 2. A Rede Neural: O Cérebro do Dino
A rede neural artificial é inspirada no cérebro biológico. Ela recebe informações (entradas), processa-as e toma uma decisão (saídas).

No nosso projeto, a rede tem **3 camadas**:

### Camada 1: Entrada (Os Sensores do Dino)
A rede recebe **6 valores de entrada** em tempo real sobre o estado do jogo:
1. **Distância até o obstáculo:** Quão perto está o perigo.
2. **Largura do obstáculo:** O tamanho horizontal do obstáculo.
3. **Altura do obstáculo:** Onde o obstáculo está verticalmente (se está no chão ou no ar).
4. **Comprimento (Altura física) do obstáculo:** A altura física dele.
5. **Velocidade do jogo:** Quão rápido o cenário está se movendo.
6. **Posição Y do dinossauro:** Se o dino já está pulando ou voando.
7. **Bias (Viés):** Um valor fixo constante (`1.0`) que serve para dar flexibilidade à rede (como a constante linear $b$ na equação da reta $y = ax + b$).

---

### Camada 2: Oculta (O Processamento)
Contém **6 neurônios ocultos** + **1 Bias**.
* Cada conexão entre os sensores e os neurônios ocultos tem um **Peso (Weight)**. O peso representa a "importância" de cada sensor.
* O neurônio faz a **Média Ponderada** das entradas multiplicadas por seus respectivos pesos:
  $$\text{Soma} = (Entrada_1 \times Peso_1) + (Entrada_2 \times Peso_2) + \dots + Bias$$
* Em seguida, passa esse resultado por uma **Função de Ativação** chamada **ReLU**:
  * Se a soma for menor que zero, o neurônio "desliga" (retorna 0).
  * Se for maior que zero, ele deixa passar o valor original.
  * *Explicação simples para alunos:* É como um interruptor que só liga se a pressão sobre ele for positiva.

---

### Camada 3: Saída (As Ações)
Contém **3 neurônios**:
1. **Neurônio de Pular:** Se a saída for maior que 0, o dino pula.
2. **Neurônio de Abaixar:** Se a saída for maior que 0, o dino se agacha.
3. **Neurônio de Voar:** Se a saída for maior que 0 (e o avião estiver disponível), o dino voa.

---

## 3. O Algoritmo Genético: Como a IA Aprende
No início, a população de dinossauros é criada com **pesos totalmente aleatórios**. Consequentemente, a maioria morre imediatamente batendo no primeiro cacto.

O processo de aprendizado imita a **Seleção Natural de Charles Darwin**:

1. **Avaliação (Fitness/Aptidão):** Cada dinossauro ganha pontos (fitness) enquanto sobrevive. Se ele estiver correndo no chão, ganha mais pontos do que se estiver pulando ou voando sem necessidade (incentivo para não ficar pulando à toa).
2. **Seleção e Elitismo:** Quando toda a geração morre, identificamos o dinossauro que teve a maior pontuação. O cérebro desse melhor dinossauro (seu conjunto de pesos, ou "DNA") é salvo.
3. **Reprodução por Clonagem:** Criamos uma nova geração de clones que copiam os pesos exatos deste melhor dinossauro.
4. **Mutação:** Para buscar soluções ainda melhores, aplicamos pequenas alterações aleatórias (mutações) nos pesos dos clones. Existem três tipos de mutação no código:
   * **Nova Ideia:** Um peso é substituído por um valor totalmente aleatório.
   * **Ajuste de Intensidade:** Um peso é multiplicado por um fator (ex: 0.5 a 1.5).
   * **Ajuste Fino:** Um pequeno valor de ruído é somado ao peso.
5. **Próxima Geração:** O ciclo recomeça. Com o passar das gerações, os dinossauros aprendem padrões complexos, como abaixar para pássaros altos e pular cactos duplos.

---

## 4. Como interagir e demonstrar em sala de aula

Ao executar o arquivo `main.py`, você pode utilizar as seguintes teclas para demonstrar a evolução ao vivo:

* **Tecla `M`:** Alterna entre o modo **Inteligência Artificial (IA)** e o modo **Jogador**. Você pode jogar manualmente para mostrar aos alunos a dificuldade do jogo.
* **Seta para a Direita `→`:** Aumenta a velocidade da simulação (1x, 2x, 4x, 8x, 16x, 32x). Permite que a IA passe de geração em segundos para treinar rapidamente.
* **Seta para a Esquerda `←`:** Diminui a velocidade de simulação, permitindo que os alunos vejam as tomadas de decisão da IA em câmera lenta.
* **Tecla `ESC`:** Oculta a renderização gráfica do jogo e roda a simulação em segundo plano. Isso permite que a IA treine muito mais rápido, pois o computador não perde tempo desenhando na tela. Pressione `ESC` novamente para voltar a ver os dinossauros.
