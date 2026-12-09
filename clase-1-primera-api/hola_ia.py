"""Primera llamada a un modelo de IA en la nube (Gemini o DeepSeek)."""
import ia

cliente, modelo = ia.cliente_chat()
respuesta = cliente.chat.completions.create(
    model=modelo,
    messages=[{"role": "user", "content": "Cuéntame en una frase un cuento de un ajolote."}],
)
print(respuesta.choices[0].message.content)
