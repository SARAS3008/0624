from fastapi import APIRouter

from backend.algorithms.registry import OPERATOR_CATALOG, OPERATOR_META

router = APIRouter()


@router.get("/operators")
def list_operators() -> dict:
    return {"operators": OPERATOR_META, "catalog": OPERATOR_CATALOG}
