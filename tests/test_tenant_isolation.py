import asyncio

from src.rag import retriever


class FakeResult:
    def all(self):
        return []

    def scalars(self):
        return self


class FakeDB:
    def __init__(self):
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        return FakeResult()


def test_rag_search_filters_by_tenant(monkeypatch):
    async def run_test():
        tenant_id = 42
        db = FakeDB()

        monkeypatch.setattr(
            retriever,
            "generate_embedding",
            lambda question: [0.1] * 384,
        )

        await retriever.search_similar_chunks(
            db=db,
            tenant_id=tenant_id,
            question="Oracle department",
            limit=5,
        )

        assert len(db.statements) == 2

        for statement in db.statements:
            compiled = statement.compile()
            assert tenant_id in compiled.params.values()

            sql = str(compiled)
            assert "tenant_id" in sql

    asyncio.run(run_test())
