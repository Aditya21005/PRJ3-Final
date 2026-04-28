 # main.py

from core.llm_gemini import GeminiLLM
from core.shared_state import SharedState

from agents.transaction_classifier import TransactionClassifier
from agents.spending_analyzer import SpendingAnalyzer
from agents.budget_advisor import BudgetAdvisor
from agents.investment_advisor import InvestmentAdvisor

# -------------------------------------------------------------
# INSERT YOUR GOOGLE GEMINI API KEY HERE:
GEMINI_API_KEY = ""
# -------------------------------------------------------------

def run_financial_workflow():
    llm = GeminiLLM(api_key=GEMINI_API_KEY)
    state = SharedState()

    # 1. Agents
    classifier = TransactionClassifier()
    analyzer = SpendingAnalyzer()
    budget_agent = BudgetAdvisor(llm)
    investment_agent = InvestmentAdvisor(llm)

    # ---------------------------------------------------------
    # STEP 1 — RAW INPUT
    transactions = [500, 200, 800, 1200]   # Example
    # ---------------------------------------------------------

    # STEP 2 — Classify Transactions
    classified = classifier.run(transactions)

    # STEP 3 — Spending Analysis
    state.spending_summary = analyzer.run(classified)

    # STEP 4 — Budget Advisor using Gemini
    state.budget_summary = budget_agent.run(state.spending_summary)

    # STEP 5 — Investment Advisor using Gemini
    state.investment_plan = investment_agent.run(state.budget_summary)

    return state


if __name__ == "__main__":
    output = run_financial_workflow()

    print("\n===== SPENDING SUMMARY =====")
    print(output.spending_summary)

    print("\n===== BUDGET REPORT =====")
    print(output.budget_summary)

    print("\n===== INVESTMENT PLAN =====")
    print(output.investment_plan)
