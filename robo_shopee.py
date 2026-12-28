import os
import pandas as pd
import requests
from google import genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
LINK_PLANILHA = os.environ.get("LINK_PLANILHA")
WEBHOOK_STATUS = os.environ.get("WEBHOOK_STATUS")

# Credenciais WhatsApp (Green-API)
WPP_ID = os.environ.get("WPP_ID")
WPP_TOKEN = os.environ.get("WPP_TOKEN")
WPP_GRUPO = os.environ.get("WPP_GRUPO")

# Credenciais Página do Facebook (Graph API)
FB_PAGE_ID = os.environ.get("FB_PAGE_ID")
FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")

client = genai.Client(api_key=GEMINI_API_KEY)
url_csv = "https://docs.google.com/spreadsheets/d/1Bb5NMZo8qZnIDeHMC4uRKEaMgmZen7hwehsGZ1zvq1w"/export?format=csv"

def rodar_automacao():
    df = pd.read_csv(url_csv)
    df.columns = [str(c).strip().lower() for c in df.columns]

    pendentes = df[df["status"].astype(str).str.strip().str.lower() == "pendente"]
    if pendentes.empty:
        print("Nenhuma oferta pendente na planilha.")
        return

    idx = pendentes.index[0]
    item = pendentes.loc[idx]
    linha_planilha = int(idx) + 2

    produto = str(item["produto"]).strip()
    preco = str(item["preco"]).strip()
    link = str(item["link_afiliado"]).strip()
    img_url = str(item.get("imagem_url", "")).strip()

    prompt = f"""
    Escreva uma chamada curta, viciante e com gatilho de urgência para um grupo de achadinhos da Shopee.
    Produto: {produto}
    Preço promocional: {preco}
    Regras:
    - Máximo 4 linhas curtas e diretas.
    - Use 3 emojis chamativos (🔥, 😱, ⚡).
    - Não use asteriscos (**) nem hashtags (#).
    - Termine chamando para clicar no link abaixo antes que o estoque acabe.
    """

    resposta = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    legenda = f"{resposta.text.strip()}\n\n🛒 Compre na Shopee: {link}"
    postou_em_algum = False

    # 1. Posta no Grupo do WhatsApp (se configurado)
    if WPP_ID and WPP_TOKEN and WPP_GRUPO:
        url_wpp = f"https://green-api.com{WPP_ID}/sendMessage/{WPP_TOKEN}"
        r_wpp = requests.post(url_wpp, json={"chatId": WPP_GRUPO, "message": legenda})
        print("WhatsApp Status:", r_wpp.status_code, r_wpp.text)
        if r_wpp.status_code == 200:
            postou_em_algum = True

    # 2. Posta na Página do Facebook (se configurado)
    if FB_PAGE_ID and FB_ACCESS_TOKEN:
        if img_url.startswith("http"):
            url_fb = f"https://facebook.com{FB_PAGE_ID}/photos"
            payload_fb = {"url": img_url, "caption": legenda, "access_token": FB_ACCESS_TOKEN}
        else:
            url_fb = f"https://facebook.com{FB_PAGE_ID}/feed"
            payload_fb = {"message": legenda, "access_token": FB_ACCESS_TOKEN}
        r_fb = requests.post(url_fb, data=payload_fb)
        print("Facebook Status:", r_fb.status_code, r_fb.text)
        if r_fb.status_code == 200:
            postou_em_algum = True

    # Marca como "postado" na planilha se enviou com sucesso
    if postou_em_algum and WEBHOOK_STATUS:
        requests.post(WEBHOOK_STATUS, json={"linha": linha_planilha})
        print(f"Linha {linha_planilha} marcada como postada!")

if __name__ == "__main__":
    rodar_automacao()

