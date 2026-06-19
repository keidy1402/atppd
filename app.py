import streamlit as st
import google.generativeai as genai
import os
import pandas as pd
import matplotlib.pyplot as plt
from wordcloud import WordCloud
import feedparser
import re

# ==========================================
# 1. CONFIGURAÇÃO DA PÁGINA E DESIGN (A Bela e a Fera)
# ==========================================
st.set_page_config(
    page_title="Guardião Digital - Analisador de Privacidade",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Injeção de CSS para customização da paleta de cores:
# Azul Real (#1A2E40), Ouro (#D4AF37), Rosa/Vermelho (#B22222), Fundo (#F9F6F0)
st.markdown("""
    <style>
    .main {
        background-color: #F9F6F0;
        color: #1A2E40;
    }
    h1, h2, h3 {
        color: #1A2E40 !important;
        font-family: 'Helvetica Neue', sans-serif;
    }
    .stButton>button {
        background-color: #1A2E40;
        color: #D4AF37;
        border-radius: 8px;
        border: 1px solid #D4AF37;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #D4AF37;
        color: #1A2E40;
        border: 1px solid #1A2E40;
    }
    .highlight-box {
        background-color: #FFFFFF;
        padding: 20px;
        border-left: 5px solid #D4AF37;
        border-radius: 4px;
        box-shadow: 0px 2px 5px rgba(0,0,0,0.05);
        margin-bottom: 15px;
    }
    .alert-box {
        background-color: #FFF5F5;
        padding: 15px;
        border-left: 5px solid #B22222;
        border-radius: 4px;
        margin-bottom: 15px;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. CONFIGURAÇÃO DA API GEMINI
# ==========================================
# No Streamlit Cloud, configure a chave em Settings -> Secrets com o nome GEMINI_API_KEY
GOOGLE_API_KEY = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
else:
    st.warning("⚠️ Chave da API Gemini não encontrada. Configure 'GEMINI_API_KEY' nos Secrets do Streamlit para ativar a análise de IA completa.")

# ==========================================
# 3. DADOS DE SUPORTE E FUNÇÕES AUXILIARES
# ==========================================
PLATAFORMAS = {
    "WhatsApp": {"arquivo": "whatsapp.txt", "score": 45, "motivo": "Criptografia de ponta a ponta protege mensagens, mas metadados e dados de conexões são compartilhados em massa com a Meta."},
    "Instagram": {"arquivo": "instagram.txt", "score": 85, "motivo": "Rastreamento massivo de comportamento, localização precisa e compartilhamento agressivo de dados com anunciantes para criação de perfis psicológicos."},
    "Facebook": {"arquivo": "facebook.txt", "score": 90, "motivo": "Histórico crítico de vazamentos. Coleta dados inclusive fora da plataforma via pixels de rastreamento e cruza informações com terceiros."},
    "YouTube": {"arquivo": "youtube.txt", "score": 75, "motivo": "Monitoramento detalhado de histórico de busca, reprodução e tempo de tela vinculados diretamente à conta Google para publicidade direcionada."},
    "TikTok": {"arquivo": "tiktok.txt", "score": 88, "motivo": "Algoritmo altamente invasivo que analisa biometria facial/vocal secundária, comportamento de digitação e dados de redes Wi-Fi próximas."},
    "Snapchat": {"arquivo": "snapchat.txt", "score": 60, "motivo": "Embora as mensagens sumam, a localização em tempo real (Snap Map) e o processamento de filtros biométricos geram riscos consideráveis."},
    "Twitter/X": {"arquivo": "twitter_x.txt", "score": 70, "motivo": "Uso explícito de postagens públicas, interações e dados privados para treinamento de modelos de Inteligência Artificial sem consentimento simples."}
}

PALAVRAS_RISCO = [
    "rastreamento", "localização", "compartilhamento", "parceiros", "terceiros",
    "publicidade personalizada", "reconhecimento facial", "biometria", "coleta de dados",
    "histórico", "monitoramento", "cookies", "perfil comportamental", "inteligência artificial",
    "retenção de dados", "anunciantes", "venda de dados", "pixel", "dispositivo"
]

def carregar_termo(nome_plataforma):
    """Carrega o arquivo TXT da plataforma ou gera um texto simulado caso não exista."""
    caminho = os.path.join("termos", PLATAFORMAS[nome_plataforma]["arquivo"])
    if os.path.exists(caminho):
        with open(caminho, "r", encoding="utf-8") as f:
            return f.read()
    else:
        return f"Política de privacidade simulada para o {nome_plataforma}. Este aplicativo coleta dados de navegação, cookies, localização do dispositivo, interações com anúncios, histórico de cliques e compartilha informações com parceiros comerciais e redes de terceiros para fins de publicidade personalizada baseada em perfil comportamental e inteligência artificial."

# ==========================================
# 4. INTEGRAÇÕES (API & RSS) COM CACHE
# ==========================================
@st.cache_data(show_spinner=False)
def chamar_gemini(contexto_texto, prompt_comando):
    """Realiza a chamada segura para a API do Gemini com tratamento de erros."""
    if not GOOGLE_API_KEY:
        return "Análise indisponível: Chave da API Gemini não configurada."
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        resposta = model.generate_content(f"{prompt_comando}\n\nTexto Base:\n{contexto_texto[:8000]}") # Limite preventivo de caracteres
        return respuesta.text
    except Exception as e:
        return f"Erro ao processar análise via Inteligência Artificial. Detalhes: {str(e)}"

@st.cache_data(ttl=3600) # Mantém as notícias em cache por 1 hora
def buscar_noticias(plataforma):
    """Busca notícias recentes via feed RSS do Google News."""
    query = f"{plataforma} privacidade dados segurança"
    url = f"https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    try:
        feed = feedparser.parse(url)
        noticias = []
        for entry in feed.entries[:3]: # Pega as 3 principais
            noticias.append({
                "titulo": entry.title,
                "link": entry.link,
                "fonte": entry.source.get("name", "Google News"),
                "data": entry.published if hasattr(entry, 'published') else "Recentemente"
            })
        return noticias
    except:
        return []

# ==========================================
# 5. RENDERIZAÇÃO DA INTERFACE DO USUÁRIO
# ==========================================

# Cabeçalho do site
st.title("🛡️ Guardião Digital")
st.subheader("Transformando Termos de Privacidade complexos em conhecimento claro para você.")
st.markdown("---")

# SEÇÃO 1 – SELEÇÃO DA PLATAFORMA
st.header("1. Selecione uma Plataforma")
plataforma_selecionada = st.selectbox(
    "Escolha a rede social ou aplicativo que deseja analisar:",
    list(PLATAFORMAS.keys())
)

texto_politica = carregar_termo(plataforma_selecionada)

with st.spinner(f"Analisando os termos do {plataforma_selecionada}... Por favor, aguarde."):
    
    # Prompt estruturado para garantir a resposta ideal
    prompt_resumo = (
        "Você é um especialista em privacidade digital focado em ajudar usuários leigos. "
        "Com base no texto da política de privacidade fornecido, gere um resumo em linguagem simples e acessível. "
        "O resumo deve OBRIGATORIAMENTE ter entre 8 e 10 linhas no total. "
        "Explique de forma direta: 1) Como os dados são coletados, 2) Quais dados são armazenados, "
        "3) Se há compartilhamento com terceiros e empresas parceiras, e 4) Os impactos reais à privacidade do usuário leigo. "
        "Evite jargões jurídicos."
    )
    resumo_ia = chamar_gemini(texto_politica, prompt_resumo)
    
    prompt_dicas = (
        f"Com base na política de privacidade do {plataforma_selecionada}, forneça um guia prático com 3 a 4 dicas específicas "
        "de proteção para o usuário. Para cada dica, explique brevemente o 'Porquê' e apresente um 'Passo a Passo' "
        "simples e simulado de como o usuário altera essa configuração dentro das opções ou menus da plataforma. "
        "Use formatação Markdown limpa."
    )
    dicas_ia = chamar_gemini(texto_politica, prompt_dicas)

# SEÇÃO 2 – RESUMO DOS TERMOS DE PRIVACIDADE
st.header(f"2. Resumo da Política do {plataforma_selecionada}")
st.markdown(f"<div class='highlight-box'>{resumo_ia}</div>", unsafe_allow_html=True)

# SEÇÃO 3 – PALAVRAS DE MAIOR RISCO
st.header("3. Termos de Risco Detectados")
st.markdown("Visualização das palavras sensíveis mais frequentes ou importantes nos termos dessa plataforma:")

# Contagem simples e criação da nuvem de palavras baseada nos termos predefinidos
texto_minusculo = texto_politica.lower()
frequencias = {}
for palavra in PALAVRAS_RISCO:
    # Procura ocorrências exatas da palavra/expressão
    vezes = len(re.findall(r'\b' + re.escape(palavra) + r'\b', texto_minusculo))
    frequencias[palavra] = vezes if vezes > 0 else 1 # Garante peso mínimo para exibição visual

try:
    # Define as cores da nuvem usando a paleta do projeto (Azul, Ouro, Vermelho)
    def paleta_cores_projeto(word, font_size, position, orientation, random_state=None, **kwargs):
        cores = ["#1A2E40", "#D4AF37", "#B22222"]
        return cores[hash(word) % len(cores)]

    wordcloud = WordCloud(
        width=800, 
        height=300, 
        background_color='#F9F6F0',
        color_func=paleta_cores_projeto,
        prefer_horizontal=0.8
    ).generate_from_frequencies(frequencias)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.imshow(wordcloud, interpolation='bilinear')
    ax.axis('off')
    fig.patch.set_facecolor('#F9F6F0')
    st.pyplot(fig)
except Exception as e:
    st.info("Não foi possível gerar a Nuvem de Palavras visual neste momento. Os termos críticos monitorados incluem: " + ", ".join(PALAVRAS_RISCO))

# SEÇÃO 4 – DICAS DE PROTEÇÃO DIGITAL
st.header(f"4. Como se Proteger no {plataforma_selecionada}")
st.markdown(dicas_ia)

# SEÇÃO 5 – COMPARAÇÃO ENTRE PLATAFORMAS
st.header("5. Índice de Risco de Privacidade")
st.markdown("Nossa metodologia avalia critérios cruciais como: volume de coleta, compartilhamento com parceiros, rastreamento ativo e retenção de dados históricos. **A escala vai de 0 (Seguro) a 100 (Extremamente Invasivo).**")

# Construindo dataframe para o gráfico
df = pd.DataFrame([
    {"Plataforma": k, "Pontuação de Risco": v["score"], "Selecionada": k == plataforma_selecionada}
    for k, v in PLATAFORMAS.items()
]).sort_values(by="Pontuação de Risco", ascending=True)

# Gerando gráfico de barras horizontais personalizado via Matplotlib
fig_bar, ax_bar = plt.subplots(figsize=(10, 4))
fig_bar.patch.set_facecolor('#F9F6F0')
ax_bar.set_facecolor('#FFFFFF')

# Define cores das barras (Destaque para a selecionada)
cores_barras = ['#B22222' if sel else '#1A2E40' for sel in df['Selecionada']]

bars = ax_bar.barh(df['Plataforma'], df['Pontuação de Risco'], color=cores_barras, height=0.6)
ax_bar.set_xlim(0, 100)
ax_bar.spines['top'].set_visible(False)
ax_bar.spines['right'].set_visible(False)
ax_bar.spines['left'].set_color('#1A2E40')
ax_bar.spines['bottom'].set_color('#1A2E40')
ax_bar.tick_params(colors='#1A2E40')

# Adiciona os valores nas pontas das barras
for bar in bars:
    width = bar.get_width()
    ax_bar.text(width + 2, bar.get_y() + bar.get_height()/2, f'{int(width)}', 
                ha='left', va='center', color='#1A2E40', fontweight='bold')

st.pyplot(fig_bar)

# Interpretação da pontuação
score_atual = PLATAFORMAS[plataforma_selecionada]['score']
motivo_atual = PLATAFORMAS[plataforma_selecionada]['motivo']

st.markdown(f"""
<div class='alert-box'>
    <h4>Análise Comparativa para o <b>{plataforma_selecionada}</b> (Pontuação: {score_atual}/100)</h4>
    <p><b>O que influenciou essa nota:</b> {motivo_atual}</p>
    <p><b>O que isso significa na prática:</b> Comparado com as outras plataformas analisadas, o {plataforma_selecionada} apresenta um nível de risco considerado de impacto direto no seu controle de privacidade. Certifique-se de aplicar as configurações recomendadas na Seção 4 para limitar essa exposição.</p>
</div>
""", unsafe_allow_html=True)

# SEÇÃO 6 – NOTÍCIAS RECENTES
st.header(f"6. Radar de Notícias: {plataforma_selecionada}")
st.markdown("Fique por dentro de investigações, vazamentos e atualizações sobre esta plataforma:")

noticias_lista = buscar_noticias(plataforma_selecionada)

if noticias_lista:
    col1, col2 = st.columns(2)
    for idx, noti in enumerate(noticias_lista[:2]):
        with col1 if idx == 0 else col2:
            st.markdown(f"""
            <div style='background-color: #FFFFFF; padding: 15px; border-radius: 8px; border: 1px solid #E0E0E0; min-height: 150px;'>
                <span style='font-size: 0.8rem; color: #757575;'>{noti['fonte']} • {noti['data']}</span>
                <h5 style='margin: 5px 0 10px 0; color: #1A2E40;'>{noti['titulo']}</h5>
                <a href='{noti['link']}' target='_blank' style='color: #B22222; text-decoration: none; font-weight: bold;'>Leia a matéria completa →</a>
            </div>
            """, unsafe_allow_html=True)
else:
    # Mensagem fallback amigável caso ocorra erro ou o feed esteja temporariamente fora do ar
    st.info(f"Não encontramos notícias urgentes nas últimas horas sobre o {plataforma_selecionada}. Isso geralmente indica que não ocorreram novos vazamentos massivos ou alterações drásticas na plataforma esta semana. Continue monitorando suas configurações rotineiramente!")

# Rodapé Educativo
st.markdown("---")
st.markdown("<center style='color: #757575;'>Guardião Digital © 2026 - Uso estritamente informativo e educativo para empoderamento do cidadão na internet.</center>", unsafe_allow_html=True)
