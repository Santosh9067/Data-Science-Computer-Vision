from langchain_ollama import Ollama

# load AI model from ollama
llm = Ollama(model="mistral")

print("\n Welcome to your AI Agent! Ask me anything you want to know or discuss.")

while True:
    question = input("Your question (or type 'exit' to quit): ")
    if question.lower() == 'exit':
        print("Goodbye! Thank you for using the AI Agent.")
        break
    response = llm.invoke(question)
    print(f"AI Response: {response}")

