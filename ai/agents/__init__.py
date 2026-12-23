from ai.agents import documents, finance, hr, orders, stock

# name -> (description used by the router, function that runs the agent)
AGENTS = {
    "stock": ("stock levels, availability, warehouses, stock transfers", stock.run),
    "orders": ("sales orders: can an order like O-1001 be fulfilled", orders.run),
    "documents": ("company policies and procedures, returns, rules", documents.run),
    "hr": ("HR: leave, onboarding, employee policies", hr.run),
    "finance": ("finance: invoices, expenses, approvals, payment terms", finance.run),
}
