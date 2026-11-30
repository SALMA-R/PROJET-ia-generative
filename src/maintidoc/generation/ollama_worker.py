"""Client Ollama isolé : fermeture du client lors d'un arrêt de protection."""

import contextlib
import json
import sys


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_ollama import ChatOllama

        prompt = ChatPromptTemplate.from_messages(
            [("system", request["system"]), ("human", request["human"])]
        )
        model = ChatOllama(**request["options"])
        answer = (prompt | model).invoke({"question": request["question"], "data": request["data"]})
    print(json.dumps({"text": answer.content}, ensure_ascii=True))


if __name__ == "__main__":
    main()
