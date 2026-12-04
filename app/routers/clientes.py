from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Cliente, Reserva
from app.schemas import ClienteCreate, ClienteOut, ClientePatch, ReservaOut, patch_values


router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.post("", response_model=ClienteOut, status_code=status.HTTP_201_CREATED)
async def criar_cliente(payload: ClienteCreate, session: AsyncSession = Depends(get_session)):
    cliente = Cliente(**payload.model_dump())
    session.add(cliente)
    await session.commit()
    await session.refresh(cliente)
    return cliente


@router.get("", response_model=list[ClienteOut])
async def listar_clientes(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(Cliente).order_by(Cliente.id))).all()


@router.get("/{cliente_id}/reservas", response_model=list[ReservaOut])
async def listar_reservas_do_cliente(cliente_id: int, session: AsyncSession = Depends(get_session)):
    if not await session.get(Cliente, cliente_id):
        raise HTTPException(404, "Cliente não encontrado")
    return (await session.scalars(
        select(Reserva).where(Reserva.cliente_id == cliente_id).order_by(Reserva.data_inicio.desc())
    )).all()


@router.get("/{cliente_id}", response_model=ClienteOut)
async def obter_cliente(cliente_id: int, session: AsyncSession = Depends(get_session)):
    cliente = await session.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(404, "Cliente não encontrado")
    return cliente


@router.patch("/{cliente_id}", response_model=ClienteOut)
async def atualizar_cliente(cliente_id: int, payload: ClientePatch, session: AsyncSession = Depends(get_session)):
    cliente = await session.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(404, "Cliente não encontrado")
    for field, value in patch_values(payload).items():
        setattr(cliente, field, value)
    await session.commit()
    await session.refresh(cliente)
    return cliente


@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_cliente(cliente_id: int, session: AsyncSession = Depends(get_session)):
    cliente = await session.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(404, "Cliente não encontrado")
    has_reservations = await session.scalar(
        select(Reserva.id).where(Reserva.cliente_id == cliente_id).limit(1)
    )
    if has_reservations:
        raise HTTPException(409, "Não é possível excluir cliente que possui reservas")
    await session.delete(cliente)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
