from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum as SqlEnum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SituacaoSala(str, Enum):
    DISPONIVEL = "DISPONIVEL"
    INDISPONIVEL = "INDISPONIVEL"


class StatusReserva(str, Enum):
    AGENDADA = "AGENDADA"
    REALIZADA = "REALIZADA"
    CANCELADA = "CANCELADA"


class Unidade(Base):
    __tablename__ = "unidades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    endereco: Mapped[str] = mapped_column(String(255), nullable=False)
    cidade: Mapped[str] = mapped_column(String(120), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    salas: Mapped[list["Sala"]] = relationship(back_populates="unidade")


class Sala(Base):
    __tablename__ = "salas"
    __table_args__ = (CheckConstraint("capacidade_maxima > 0", name="chk_salas_capacidade"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    unidade_id: Mapped[int] = mapped_column(ForeignKey("unidades.id", ondelete="RESTRICT"), nullable=False)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    capacidade_maxima: Mapped[int] = mapped_column(Integer, nullable=False)
    situacao: Mapped[SituacaoSala] = mapped_column(
        SqlEnum(SituacaoSala, native_enum=True, values_callable=lambda cls: [item.value for item in cls]),
        nullable=False,
        default=SituacaoSala.DISPONIVEL,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    unidade: Mapped[Unidade] = relationship(back_populates="salas")
    reservas: Mapped[list["Reserva"]] = relationship(back_populates="sala")


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    documento: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    telefone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    reservas: Mapped[list["Reserva"]] = relationship(back_populates="cliente")


class Reserva(Base):
    __tablename__ = "reservas"
    __table_args__ = (
        CheckConstraint("qtd_participantes > 0", name="chk_reservas_participantes"),
        CheckConstraint("data_fim > data_inicio", name="chk_reservas_periodo"),
        Index("idx_reservas_conflito", "sala_id", "status", "data_inicio", "data_fim"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sala_id: Mapped[int] = mapped_column(ForeignKey("salas.id", ondelete="RESTRICT"), nullable=False)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id", ondelete="RESTRICT"), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    data_inicio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    data_fim: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    qtd_participantes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[StatusReserva] = mapped_column(
        SqlEnum(StatusReserva, native_enum=True, values_callable=lambda cls: [item.value for item in cls]),
        nullable=False,
        default=StatusReserva.AGENDADA,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    sala: Mapped[Sala] = relationship(back_populates="reservas")
    cliente: Mapped[Cliente] = relationship(back_populates="reservas")


Index("idx_salas_unidade", Sala.unidade_id)
