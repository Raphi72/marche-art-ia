from google import genai

client = genai.Client(api_key="AIzaSyAgo6-Mc1X5xf7ulfENANLwW-j1r6z7aaA")

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Dis juste 'OK' si tu fonctionnes."
)

print(response.text)
