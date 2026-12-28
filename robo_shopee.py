import os
import pandas as pd
import requests
from google import genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CANAL_ID = os.environ.get("CANAL_ID")
LINK_PLANILHA = os.environ.get("LINK_PLANILHA")
WEBHOOK_STATUS = os.environ.get("WEBHOOK_STATUS")

client = genai.Client(api_key=GEMINI_API_KEY)
url_csv = LINK_PLANILHA.split("/edit")[0] + "/export?format=csv"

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
    Escreva uma chamada curta, viciante e com gatilho de urgência para um canal de achadinhos da Shopee no Telegram.
    Produto: {produto}
    Preço promocional: {preco}
    Regras:
    - Máximo 4 linhas curtas e diretas.
    - Use 3 emojis chamativos (🔥, 😱, ⚡).
    - Não use asteriscos (**) nem hashtags (#).
    - Termine mandando clicar no link abaixo antes que o cupom acabe.
    """

    resposta = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    legenda = f"{resposta.text.strip()}\n\n🛒 Compre na Shopee: {link}"

    if img_url.startswith("http"):
        url_tg = f"https://telegram.org{TELEGRAM_TOKEN}/sendPhoto"
        payload = {"chat_id": CANAL_ID, "photo": img_url, "caption": legenda}
    else:
        url_tg = f"https://telegram.org{TELEGRAM_TOKEN}/sendMessage"
        payload = {"chat_id": CANAL_ID, "text": legenda}

    r = requests.post(url_tg, json=payload)
    print("Telegram Status:", r.status_code, r.text)

    if r.status_code == 200 and WEBHOOK_STATUS:
        requests.post(WEBHOOK_STATUS, json={"linha": linha_planilha})
        print(f"Linha {linha_planilha} marcada como postada!")

if __name__ == "__main__":
    rodar_automacao()
