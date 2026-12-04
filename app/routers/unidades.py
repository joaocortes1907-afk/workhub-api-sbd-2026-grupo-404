from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Sala, Unidade
from app.schemas import UnidadeCreate, UnidadeOut, UnidadePatch, patch_values


router = APIRouter(prefix="/unidades", tags=["Unidades"])


@router.post("", response_model=UnidadeOut, status_code=status.HTTP_201_CREATED)
async def criar_unidade(payload: UnidadeCreate, session: AsyncSession = Depends(get_session)):
    unidade = Unidade(**payload.model_dump())
    session.add(unidade)
    await session.commit()
    await session.refresh(unidade)
    return unidade


@router.get("", response_model=list[UnidadeOut])
async def listar_unidades(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(Unidade).order_by(Unidade.id))).all()


@router.get("/{unidade_id}", response_model=UnidadeOut)
async def obter_unidade(unidade_id: int, session: AsyncSession = Depends(get_session)):
    unidade = await session.get(Unidade, unidade_id)
    if not unidade:
        raise HTTPException(404, "Unidade não encontrada")
    return unidade


@router.patch("/{unidade_id}", response_model=UnidadeOut)
async def atualizar_unidade(unidade_id: int, payload: UnidadePatch, session: AsyncSession = Depends(get_session)):
    unidade = await session.get(Unidade, unidade_id)
    if not unidade:
        raise HTTPException(404, "Unidade não encontrada")
    for field, value in patch_values(payload).items():
        setattr(unidade, field, value)
    await session.commit()
    await session.refresh(unidade)
    return unidade


@router.delete("/{unidade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_unidade(unidade_id: int, session: AsyncSession = Depends(get_session)):
    unidade = await session.get(Unidade, unidade_id)
    if not unidade:
        raise HTTPException(404, "Unidade não encontrada")
    has_rooms = await session.scalar(select(Sala.id).where(Sala.unidade_id == unidade_id).limit(1))
    if has_rooms:
        raise HTTPException(409, "Não é possível excluir unidade que possui salas")
    await session.delete(unidade)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(409, "Unidade possui registros relacionados") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
