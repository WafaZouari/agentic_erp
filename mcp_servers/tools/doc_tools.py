from app.services import rag_service


def register(mcp):
    @mcp.tool()
    def search_documents(query: str, source: str | None = None) -> dict:
        """Search company policies and procedures."""
        try:
            return {"passages": rag_service.search(query, source=source)}
        except Exception as error:
            return {"error": f"Document search failed: {error}"}
