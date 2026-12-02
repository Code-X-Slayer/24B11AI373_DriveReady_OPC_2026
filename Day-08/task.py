import uuid

from langgraph.types import Command

from _24b11ai373_driveready_opc_2026.mail2track.integrations import (
    create_llm,
    save_application,
)
from _24b11ai373_driveready_opc_2026.mail2track.workflows import (
    build_team_graph,
    make_classifier,
    make_extractor,
    make_question_answerer,
)


def main() -> None:
    llm = create_llm()
    graph = build_team_graph(
        classifier=make_classifier(llm),
        extractor=make_extractor(llm),
        answer_question=make_question_answerer(llm),
        save_application=save_application,
    )
    print("Mail2Track supervisor workflow. Type 'quit' to exit.")

    while True:
        message = input("\nStudent message: ").strip()
        if message.casefold() == "quit":
            break
        if not message:
            continue

        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        result = graph.invoke({"message": message}, config)
        if "__interrupt__" in result:
            approval = result["__interrupt__"][0].value
            print("Owner review:", approval["application"])
            decision = input("Approve this save? yes/no: ").strip()
            result = graph.invoke(Command(resume=decision), config)
        print("Mail2Track:", result.get("reply", "Workflow finished without a reply."))


if __name__ == "__main__":
    main()
