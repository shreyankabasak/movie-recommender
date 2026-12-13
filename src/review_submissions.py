"""Review suggested movies one by one. Run with: python -m src.review_submissions"""
from src.submissions import list_pending, set_status


def main():
    pending = list_pending()
    if not pending:
        print("No pending suggestions.")
        return
    print(f"{len(pending)} pending suggestion(s).\n")
    for s in pending:
        print("-" * 60)
        print(f'{s["title"]} ({s["year"]}) | {s["language"]} | {s["genres"]}')
        print(s["overview"])
        choice = input("Approve (a), reject (r), or skip (press Enter)? ").strip().lower()
        if choice == "a":
            set_status(s["id"], "approved")
            print("Approved.\n")
        elif choice == "r":
            set_status(s["id"], "rejected")
            print("Rejected.\n")
        else:
            print("Skipped.\n")


if __name__ == "__main__":
    main()