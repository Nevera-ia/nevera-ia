from app.core.planner import NeveraPlanner


def main():
    planner = NeveraPlanner()

    messages = [
        {
            "role": "user",
            "content": (
                "Étudie les avantages et limites des batteries sodium-ion, "
                "compare-les aux batteries lithium-ion, puis rédige un "
                "rapport avec une analyse et une recommandation argumentée."
            )
        }
    ]

    print("Analyse de la demande par le planificateur TRINITY...\n")

    plan = planner.create_plan(messages, None)

    print("INTENTION :", plan.intent)
    print("\nSPÉCIALISTES SÉLECTIONNÉS :")

    for index, task in enumerate(plan.tasks, start=1):
        print(f"\n{index}. Spécialiste : {task.specialist}")
        print("   ID :", task.task_id)
        print("   Dépendances :", task.dependencies)
        print("   Objectif :", task.objective)


if __name__ == "__main__":
    main()