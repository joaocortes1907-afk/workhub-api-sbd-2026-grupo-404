from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.database import get_session
from app.models import Cliente, Reserva, Sala, SituacaoSala, StatusReserva
from app.schemas import ReservaCreate, ReservaDetalhe, ReservaOut, ReservaPatch, patch_values


router = APIRouter(prefix="/reservas", tags=["Reservas"])


async def reservation_by_key(session: AsyncSession, key: str, *, current_read: bool = False) -> Reserva | None:
    query = select(Reserva).where(Reserva.idempotency_key == key)
    if current_read:
        query = query.with_for_update()
    return await session.scalar(query)


@router.post("", response_model=ReservaOut, status_code=status.HTTP_201_CREATED)
async def criar_reserva(
    payload: ReservaCreate,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    session: AsyncSession = Depends(get_session),
):
    if not idempotency_key:
        raise HTTPException(400, "O header Idempotency-Key é obrigatório")
    if len(idempotency_key) > 100:
        raise HTTPException(400, "Idempotency-Key deve ter no máximo 100 caracteres")
    existing = await reservation_by_key(session, idempotency_key)
    if existing:
        response.status_code = status.HTTP_200_OK
        return existing
    # Encerra a leitura idempotente antes da transação que bloqueará a sala.
    await session.commit()

    try:
        sala = await session.scalar(
            select(Sala)
            .options(joinedload(Sala.unidade))
            .where(Sala.id == payload.sala_id)
            .with_for_update()
        )
        if not sala:
            raise HTTPException(404, "Sala não encontrada")
        # Outra chamada com a mesma chave pode ter confirmado enquanto esta aguardava o bloqueio.
        existing = await reservation_by_key(session, idempotency_key, current_read=True)
        if existing:
            await session.commit()
            response.status_code = status.HTTP_200_OK
            return existing
        if not sala.unidade.ativo:
            raise HTTPException(422, "Unidade inativa")
        if sala.situacao != SituacaoSala.DISPONIVEL:
            raise HTTPException(422, "Sala indisponível")
        if not await session.get(Cliente, payload.cliente_id):
            raise HTTPException(404, "Cliente não encontrado")
        if payload.data_fim <= payload.data_inicio:
            raise HTTPException(400, "data_fim deve ser posterior a data_inicio")
        if payload.qtd_participantes > sala.capacidade_maxima:
            raise HTTPException(422, "Quantidade de participantes excede a capacidade da sala")
        conflito = await session.scalar(
            select(Reserva.id).where(
                Reserva.sala_id == sala.id,
                Reserva.status.in_([StatusReserva.AGENDADA, StatusReserva.REALIZADA]),
                Reserva.data_inicio < payload.data_fim,
                Reserva.data_fim > payload.data_inicio,
            ).limit(1).with_for_update()
        )
        if conflito:
            raise HTTPException(409, "A sala já possui reserva nesse período")

        reserva = Reserva(
            sala_id=payload.sala_id,
            cliente_id=payload.cliente_id,
            idempotency_key=idempotency_key,
            data_inicio=payload.data_inicio,
            data_fim=payload.data_fim,
            qtd_participantes=payload.qtd_participantes,
            status=StatusReserva.AGENDADA,
        )
        session.add(reserva)
        await session.commit()
        await session.refresh(reserva)
        return reserva
    except IntegrityError as exc:
        await session.rollback()
        existing = await reservation_by_key(session, idempotency_key)
        if existing:
            response.status_code = status.HTTP_200_OK
            return existing
        raise HTTPException(409, "Não foi possível criar a reserva por conflito de integridade") from exc
    except Exception:
        await session.rollback()
        raise


@router.get("", response_model=list[ReservaOut])
async def listar_reservas(
    status_reserva: StatusReserva | None = Query(default=None, alias="status"),
    session: AsyncSession = Depends(get_session),
):
    query = select(Reserva)
    if status_reserva:
        query = query.where(Reserva.status == status_reserva)
    return (await session.scalars(query.order_by(Reserva.data_inicio))).all()


@router.get("/{reserva_id}", response_model=ReservaDetalhe)
async def obter_reserva(reserva_id: int, session: AsyncSession = Depends(get_session)):
    reserva = await session.scalar(
        select(Reserva)
        .options(joinedload(Reserva.sala).joinedload(Sala.unidade), joinedload(Reserva.cliente))
        .where(Reserva.id == reserva_id)
    )
    if not reserva:
        raise HTTPException(404, "Reserva não encontrada")
    data = ReservaOut.model_validate(reserva).model_dump()
    data.update(sala=reserva.sala, unidade=reserva.sala.unidade, cliente=reserva.cliente)
    return data


@router.patch("/{reserva_id}", response_model=ReservaOut)
async def atualizar_reserva(reserva_id: int, payload: ReservaPatch, session: AsyncSession = Depends(get_session)):
    reserva_atual = await session.get(Reserva, reserva_id)
    if not reserva_atual:
        raise HTTPException(404, "Reserva não encontrada")

    updates = patch_values(payload)
    new_room_id = updates.get("sala_id", reserva_atual.sala_id)
    new_client_id = updates.get("cliente_id", reserva_atual.cliente_id)
    new_start = updates.get("data_inicio", reserva_atual.data_inicio)
    new_end = updates.get("data_fim", reserva_atual.data_fim)
    new_people = updates.get("qtd_participantes", reserva_atual.qtd_participantes)
    new_status = updates.get("status", reserva_atual.status)

    if new_end <= new_start:
        raise HTTPException(400, "data_fim deve ser posterior a data_inicio")

    # Bloqueia a Sala antes da Reserva (mesma ordem do POST para evitar deadlock).
    sala = await session.scalar(
        select(Sala)
        .options(joinedload(Sala.unidade))
        .where(Sala.id == new_room_id)
        .with_for_update()
    )
    if not sala:
        raise HTTPException(404, "Sala não encontrada")

    reserva = await session.get(Reserva, reserva_id, with_for_update=True)
    if not reserva:
        raise HTTPException(404, "Reserva não encontrada")

    if not await session.get(Cliente, new_client_id):
        raise HTTPException(404, "Cliente não encontrado")

    if new_status != StatusReserva.CANCELADA:
        if not sala.unidade.ativo:
            raise HTTPException(422, "Unidade inativa")
        if sala.situacao != SituacaoSala.DISPONIVEL:
            raise HTTPException(422, "Sala indisponível")
        if new_people > sala.capacidade_maxima:
            raise HTTPException(422, "Quantidade de participantes excede a capacidade da sala")
        conflito = await session.scalar(
            select(Reserva.id).where(
                Reserva.id != reserva_id,
                Reserva.sala_id == new_room_id,
                Reserva.status.in_([StatusReserva.AGENDADA, StatusReserva.REALIZADA]),
                Reserva.data_inicio < new_end,
                Reserva.data_fim > new_start,
            ).limit(1).with_for_update()
        )
        if conflito:
            raise HTTPException(409, "A sala já possui reserva nesse período")

    for field, value in updates.items():
        setattr(reserva, field, value)

    await session.commit()
    await session.refresh(reserva)
    return reserva


@router.patch("/{reserva_id}/cancelar", response_model=ReservaOut)
async def cancelar_reserva(reserva_id: int, session: AsyncSession = Depends(get_session)):
    reserva = await session.get(Reserva, reserva_id, with_for_update=True)
    if not reserva:
        raise HTTPException(404, "Reserva não encontrada")
    if reserva.status == StatusReserva.CANCELADA:
        return reserva
    if reserva.status != StatusReserva.AGENDADA:
        raise HTTPException(422, "Somente reservas agendadas podem ser canceladas")
    reserva.status = StatusReserva.CANCELADA
    await session.commit()
    await session.refresh(reserva)
    return reserva


@router.delete("/{reserva_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_reserva(reserva_id: int, session: AsyncSession = Depends(get_session)):
    reserva = await session.get(Reserva, reserva_id)
    if not reserva:
        raise HTTPException(404, "Reserva não encontrada")
    await session.delete(reserva)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)