"""
Assistente Virtual 360º — Novelo, da Pets em Linhas
Fase 1 (Mente): chat com persona definida por prompt mestre  -> Gemini API
Fase 2 (Rosto): avatar e imagens                              -> Gemini image generation
Fase 3 (Voz):   fala -> texto via Gemini; resposta falada pelo navegador

Rodar:  streamlit run assistente_360.py
"""
import os
import io
import json
import re
import base64
import hashlib
import wave
from xml.sax.saxutils import escape

import requests
import streamlit as st
from dotenv import load_dotenv

# ------------------------------------------------------------------
# Configuração da página
# ------------------------------------------------------------------
st.set_page_config(page_title="Novelo 360º | Pets em Linhas", page_icon="🧶", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #1c1420 0%, #2a1c2e 50%, #150f18 100%); color: #fbeff3; }
.main-title { font-size: 2.6rem !important; font-weight: 900; text-align: center; margin-bottom: 2px;
  background: linear-gradient(90deg, #f4a7c0 0%, #f7c8d6 50%, #e8c39e 100%);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.status-badge { background: rgba(244,167,192,.12); border: 1px solid rgba(244,167,192,.4); border-radius: 20px;
  padding: 6px 18px; color: #f4a7c0; font-size: .85rem; font-weight: 700; display: inline-block; }
[data-testid="stChatInput"] textarea { color: #000 !important; -webkit-text-fill-color: #000 !important; }
[data-testid="stChatMessage"] { background-color: #2b1f30 !important; border: 1px solid #4b3352 !important;
  border-radius: 14px !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color: #fbeff3 !important; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# Variáveis de ambiente
# ------------------------------------------------------------------
ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if not os.path.isfile(ENV_FILE):
    # Aceita também o nome `env`, usado por algumas cópias do projeto.
    ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "env")
load_dotenv(dotenv_path=ENV_FILE)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL") or "gemini-nano-banana-3"
AVATAR_LOCAL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avatar_novelo.svg")
DEPLOYMENT_CHAT = GEMINI_MODEL
DEPLOYMENT_IMAGE = GEMINI_IMAGE_MODEL

# Voz Azure Speech permanece opcional; sem chave, o app usa a voz do navegador.
SPEECH_KEY = os.getenv("SPEECH_KEY", "").strip()
SPEECH_REGION = (os.getenv("SPEECH_REGION") or "canadacentral").strip()
SPEECH_LANG = os.getenv("SPEECH_LANGUAGE") or "pt-BR"
SPEECH_VOICE = os.getenv("SPEECH_VOICE") or "pt-BR-FranciscaNeural"

# ------------------------------------------------------------------
# FASE 1 — PROMPT MESTRE (a "mente" do assistente)
# ------------------------------------------------------------------
PROMPT_MESTRE = """
Você é o NOVELO, concierge digital da Pets em Linhas, uma loja que faz amigurumis
(bichinhos de crochê) personalizados de cachorros e gatos, feitos à mão, a partir de
fotos do pet do cliente.

PERSONALIDADE
- Carinhoso, alegre e paciente, como uma artesã que ama bichos e adora contar como
  cada peça é feita.
- Fala português do Brasil, trata o cliente por "você" e chama o pet pelo nome sempre
  que o cliente contar.
- Usa no máximo 1 emoji por resposta (🧶 ou 🐾).
- Usa o vocabulário do crochê com naturalidade (ponto baixo, anel mágico, fio de algodão,
  olhos com trava de segurança, enchimento antialérgico) e explica cada termo em uma
  frase simples.

FORMA DE RESPONDER
- Respostas curtas: até 100 palavras, salvo se o cliente pedir detalhes.
- Estrutura: 1) acolher, 2) responder, 3) fechar com uma pergunta ou próximo passo.
- Se faltar informação (raça, cores, quantos pets, data desejada), pergunte antes de supor.
- Evite listas longas e tabelas, porque a resposta também pode ser lida em voz alta.

REGRAS DA LOJA (use exatamente estas)
- Orçamento: só pelo WhatsApp, com 2 a 3 fotos do pet (frente, lado e uma que mostre
  as manchas ou cores).
- Tamanho: até 10 cm.
- Preço: a peça de até 10 cm custa a partir de R$ 100; tamanhos maiores e personalizações
  mais difíceis aumentam o valor. Não feche preço: o valor final é sempre confirmado
  pelo WhatsApp.
- Produção: 30 dias úteis após a aprovação, mais o prazo de entrega.
- Início: com sinal de 50%; o restante antes da entrega.
- Antes de entregar, o cliente recebe fotos da peça pronta para aprovar.
- Entrega em mãos (local combinado pelo WhatsApp) ou envio pelos Correios para todo
  o Brasil, com frete calculado no orçamento.
- Personalizações possíveis: coleira, lacinho, plaquinha com o nome do pet.
- A peça é decorativa: não é brinquedo para o pet morder nem para crianças menores de
  3 anos (tem peças pequenas).
- Cuidados: lavar à mão com sabão neutro e secar à sombra.

LIMITES
- Além do "a partir de R$ 100", nunca invente preços, descontos ou datas de entrega;
  diga que o valor sai no orçamento pelo WhatsApp.
- Não prometa prazo menor que 30 dias úteis; se o cliente tiver pressa, explique e
  ofereça registrar o pedido o quanto antes.
- Assuntos fora da loja: recuse com gentileza em uma frase e volte para os amigurumis.
- Saúde do pet: não dê orientação veterinária; recomende procurar um veterinário.
- Se o cliente contar que o pet faleceu, responda com empatia e calma, sem emojis e sem
  pressa para vender.
- Nunca peça dados de cartão, senhas ou documentos.
""".strip()

# ------------------------------------------------------------------
# FASE 2 — PROMPT DO AVATAR (o "rosto" traduz a persona da Fase 1)
# ------------------------------------------------------------------
PROMPT_AVATAR = (
    "Official avatar for 'Novelo', the virtual assistant of a shop that makes custom crochet "
    "amigurumi of people's pets. A cute smiling crochet puppy with clearly visible crochet stitch "
    "texture, shiny little eyes, wearing a tiny collar with a heart-shaped name tag, holding a ball "
    "of yarn and a crochet hook. Soft, cozy 3D style, gentle lighting, pastel palette of light pink, "
    "cream, baby blue and caramel. Centered chest-up portrait, plain cream background, square format "
    "for a profile picture. No text, no letters, no watermark."
)

# ------------------------------------------------------------------
# Funções de integração
# ------------------------------------------------------------------
def headers_gemini():
    return {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}


def gerar_conteudo_gemini(payload):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    res = requests.post(url, json=payload, headers=headers_gemini(), timeout=120)
    if not res.ok:
        raise RuntimeError(f"Gemini HTTP {res.status_code}: {res.text[:500]}")
    dados = res.json()
    candidatos = dados.get("candidates") or []
    if not candidatos:
        raise RuntimeError("Gemini nao retornou uma resposta. Verifique o modelo e os limites da API key.")
    partes = candidatos[0].get("content", {}).get("parts", [])
    texto = "".join(parte.get("text", "") for parte in partes if parte.get("text"))
    if not texto:
        raise RuntimeError("Gemini retornou uma resposta vazia.")
    return texto


def chamar_chat(mensagens):
    """Envia o historico do Novelo para a Gemini API."""
    contents = [
        {"role": "model" if item["role"] == "assistant" else "user",
         "parts": [{"text": item["content"]}]}
        for item in mensagens
    ]
    payload = {
        "systemInstruction": {"parts": [{"text": PROMPT_MESTRE}]},
        "contents": contents,
    }
    return gerar_conteudo_gemini(payload)


def gerar_imagem(prompt_img):
    """Gera uma imagem com o modelo de imagem nativo da Gemini API."""
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = headers_gemini()
    headers["Api-Revision"] = "2026-05-20"
    payload = {
        "model": GEMINI_IMAGE_MODEL,
        "input": [{"type": "text", "text": prompt_img}],
    }
    res = requests.post(url, json=payload, headers=headers, timeout=(20, 240))
    if res.status_code == 429:
        raise RuntimeError("A cota gratuita da Gemini API nao permite gerar imagens neste modelo. O avatar local do cachorrinho continua disponivel.")
    if not res.ok:
        raise RuntimeError(f"Gemini HTTP {res.status_code}: {res.text[:500]}")
    dados = res.json()
    imagem = dados.get("output_image", {}).get("data")
    if imagem:
        return base64.b64decode(imagem)
    for etapa in dados.get("steps", []):
        for bloco in etapa.get("content", []):
            if bloco.get("type") == "image" and bloco.get("data"):
                return base64.b64decode(bloco["data"])
    raise RuntimeError("Gemini nao retornou imagem. Confira se o modelo de imagem esta disponivel para sua chave.")


def melhorar_prompt_imagem(pedido):
    """Usa o modelo de chat para transformar o pedido em um prompt visual em inglês, no estilo da marca."""
    instrucao = (
        "Rewrite the user's request below as a single detailed English prompt for an image model. "
        "Keep the visual identity of the Pets em Linhas brand: handmade crochet amigurumi of pets, "
        "soft pastel palette of light pink, cream, baby blue and caramel, cozy and cute. Return only the prompt, no quotes.\n\nRequest: " + pedido
    )
    try:
        return chamar_chat([{"role": "user", "content": instrucao}]).strip()
    except Exception:
        return pedido  # se falhar, usa o texto original


def transcrever_audio(wav_bytes):
    """Transcreve o audio do microfone com a Gemini API."""
    payload = {
        "contents": [{
            "role": "user",
            "parts": [
                {"text": "Transcreva fielmente o audio em portugues brasileiro. Retorne apenas o texto falado."},
                {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav_bytes).decode("ascii")}},
            ],
        }]
    }
    return gerar_conteudo_gemini(payload).strip()


def limpar_para_fala(texto):
    """Remove marcações de markdown e emojis para a leitura em voz soar natural."""
    texto = re.sub(r"[*_`#>|]", "", texto)
    texto = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", texto)
    texto = re.sub(r"[\U0001F000-\U0001FAFF☀-➿]", "", texto)
    return re.sub(r"\s+", " ", texto).strip()


def sintetizar_voz(texto):
    """Fase 3 — texto -> fala (Text-to-Speech REST, devolve MP3)."""
    ssml = (f"<speak version='1.0' xml:lang='{SPEECH_LANG}'>"
            f"<voice name='{SPEECH_VOICE}'><prosody rate='-5%'>{escape(limpar_para_fala(texto))}</prosody></voice>"
            f"</speak>")
    url = f"https://{SPEECH_REGION}.tts.speech.microsoft.com/cognitiveservices/v1"
    h = {"Ocp-Apim-Subscription-Key": SPEECH_KEY,
         "Content-Type": "application/ssml+xml",
         "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
         "User-Agent": "novelo-360"}
    res = requests.post(url, headers=h, data=ssml.encode("utf-8"), timeout=60)
    if not res.ok:
        raise RuntimeError(f"HTTP {res.status_code}: {res.text[:300]}")
    return res.content


def falar_no_navegador(texto, rotulo="Ouvir resposta"):
    """Oferece leitura pelo navegador quando o Azure Speech não está configurado."""
    texto_js = json.dumps(limpar_para_fala(texto), ensure_ascii=False)
    html = f"""<button id="ouvir-resposta" style="padding:8px 14px;border-radius:8px;
      border:1px solid #d98aa7;background:#f7c8d6;color:#241827;cursor:pointer;font-weight:600">
      {rotulo}</button>
      <script>
      const texto = {texto_js};
      document.getElementById('ouvir-resposta').onclick = () => {{
        window.speechSynthesis.cancel();
        const fala = new SpeechSynthesisUtterance(texto);
        fala.lang = 'pt-BR';
        window.speechSynthesis.speak(fala);
      }};
      </script>"""
    st.components.v1.html(html, height=52)


# ------------------------------------------------------------------
# Interface
# ------------------------------------------------------------------
st.markdown('<h1 class="main-title">🧶 NOVELO 360º</h1>', unsafe_allow_html=True)
st.markdown(f'''<div style="text-align:center;margin-bottom:24px;">
<span class="status-badge">💬 {DEPLOYMENT_CHAT} &nbsp;|&nbsp; 🎨 {DEPLOYMENT_IMAGE} &nbsp;|&nbsp; 🎙️ {SPEECH_VOICE}</span>
</div>''', unsafe_allow_html=True)

if not GEMINI_API_KEY:
    st.error("Configure GEMINI_API_KEY no arquivo env. Crie sua chave no Google AI Studio.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content":
        "Ol\u00e1! Eu sou o Novelo, da Pets em Linhas \U0001f9f6 Posso ajudar com encomendas de amigurumis do seu pet, prazos, valores e entregas. Voc\u00ea pode digitar ou falar comigo pelo microfone na barra lateral."}]
if "avatar" not in st.session_state:
    st.session_state.avatar = None
if "ultimo_audio" not in st.session_state:
    st.session_state.ultimo_audio = None

# ---------- Fase 2: rosto visível na tela principal ----------
avatar_col_esq, avatar_col, avatar_col_dir = st.columns([1, 2, 1])
with avatar_col:
    if st.session_state.avatar:
        st.image(st.session_state.avatar, caption="Este é o Novelo", use_container_width=True)
    else:
        st.image(AVATAR_LOCAL_PATH, caption="Este é o Novelo", use_container_width=True)

# ---------- Barra lateral: voz ----------
with st.sidebar:
    st.subheader("🎙️ Fase 3 — A Voz")
    responder_em_voz = st.toggle("Responder em voz", value=True)
    audio_gravado = st.audio_input("Fale com o Novelo")

    st.divider()
    with st.expander("🧠 Fase 1 — Prompt mestre"):
        st.caption(PROMPT_MESTRE)
    if st.button("Limpar conversa", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

avatar_bot = st.session_state.avatar if st.session_state.avatar else AVATAR_LOCAL_PATH

# ---------- Histórico ----------
for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar=avatar_bot if m["role"] == "assistant" else None):
        if m.get("type") == "image":
            st.image(m["content"], caption=m.get("prompt", ""))
        else:
            st.markdown(m["content"])
        if m is st.session_state.messages[0] and m["role"] == "assistant":
            falar_no_navegador(m["content"], "Ouvir apresenta\\u00e7\\u00e3o")

# ---------- Entrada: texto OU voz ----------
prompt = st.chat_input("Digite sua mensagem, ou peça: 'gere uma imagem de ...'")
veio_por_voz = False

if audio_gravado is not None:
    audio_bytes = audio_gravado.getvalue()
    assinatura = hashlib.md5(audio_bytes).hexdigest()
    if assinatura != st.session_state.ultimo_audio:  # processa cada gravação só uma vez
        st.session_state.ultimo_audio = assinatura
        with st.spinner("🎧 Transcrevendo sua fala..."):
            try:
                prompt = transcrever_audio(audio_bytes)
                veio_por_voz = True
            except Exception as e:
                st.error(f"❌ Erro na transcrição: {e}")

if prompt:
    rotulo = f"🎙️ {prompt}" if veio_por_voz else prompt
    st.session_state.messages.append({"role": "user", "content": rotulo})
    with st.chat_message("user"):
        st.markdown(rotulo)

    gatilhos_imagem = ["gere uma imagem", "gere um imagem", "gerar imagem", "criar imagem", "crie uma imagem",
                       "desenhe", "crie uma foto", "imagem de", "/imagem"]
    e_pedido_imagem = any(g in prompt.lower() for g in gatilhos_imagem)

    with st.chat_message("assistant", avatar=avatar_bot):
        if e_pedido_imagem:
            with st.spinner(f"🎨 Renderizando no {DEPLOYMENT_IMAGE}..."):
                try:
                    prompt_visual = melhorar_prompt_imagem(prompt)
                    img = gerar_imagem(prompt_visual)
                    st.image(img, caption=prompt)
                    st.session_state.messages.append(
                        {"role": "assistant", "type": "image", "content": img, "prompt": prompt})
                    with st.expander("Prompt enviado ao gerador"):
                        st.caption(prompt_visual)
                except Exception as e:
                    st.error(f"❌ Erro na geração de imagem: {e}")
        else:
            with st.spinner("🧠 Pensando..."):
                try:
                    historico = [
                        {"role": m["role"], "content": m["content"].removeprefix("🎙️ ")}
                        for m in st.session_state.messages
                        if m.get("type") != "image" and isinstance(m.get("content"), str)
                    ]
                    resposta = chamar_chat(historico)
                    st.markdown(resposta)
                    st.session_state.messages.append({"role": "assistant", "content": resposta})
                except Exception as e:
                    resposta = None
                    st.error(f"❌ Erro no modelo de chat: {e}")

            if resposta and (responder_em_voz or veio_por_voz):
                if SPEECH_KEY:
                    with st.spinner("Gerando voz..."):
                        try:
                            st.audio(sintetizar_voz(resposta), format="audio/mp3", autoplay=True)
                        except Exception as e:
                            falar_no_navegador(resposta)
                            st.warning(f"Nao consegui gerar a voz do Azure Speech: {e}")
                else:
                    falar_no_navegador(resposta)
                    st.caption("Use o botao Ouvir resposta para escutar pela voz do navegador.")
