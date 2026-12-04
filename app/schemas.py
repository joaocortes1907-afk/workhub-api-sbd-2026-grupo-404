from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models import SituacaoSala, StatusReserva


def mysql_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UnidadeCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    endereco: str = Field(min_length=1, max_length=255)
    cidade: str = Field(min_length=1, max_length=120)
    ativo: bool = True


class UnidadePatch(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    endereco: str | None = Field(default=None, min_length=1, max_length=255)
    cidade: str | None = Field(default=None, min_length=1, max_length=120)
    ativo: bool | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Campos informados não podem ser nulos")
        return self


class UnidadeOut(ReadModel):
    id: int
    nome: str
    endereco: str
    cidade: str
    ativo: bool
    created_at: datetime


class SalaCreate(BaseModel):
    unidade_id: int = Field(gt=0)
    nome: str = Field(min_length=1, max_length=120)
    capacidade_maxima: int = Field(gt=0)
    situacao: SituacaoSala = SituacaoSala.DISPONIVEL


class SalaPatch(BaseModel):
    unidade_id: int | None = Field(default=None, gt=0)
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    capacidade_maxima: int | None = Field(default=None, gt=0)
    situacao: SituacaoSala | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Campos informados não podem ser nulos")
        return self


class SalaOut(ReadModel):
    id: int
    unidade_id: int
    nome: str
    capacidade_maxima: int
    situacao: SituacaoSala
    created_at: datetime


class ClienteCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=150)
    email: EmailStr
    documento: str = Field(min_length=1, max_length=20)
    telefone: str | None = Field(default=None, max_length=30)


class ClientePatch(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    documento: str | None = Field(default=None, min_length=1, max_length=20)
    telefone: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")
        if any(getattr(self, name) is None for name in (self.model_fields_set - {"telefone"})):
            raise ValueError("Campos informados não podem ser nulos")
        return self


class ClienteOut(ReadModel):
    id: int
    nome: str
    email: EmailStr
    documento: str
    telefone: str | None
    created_at: datetime


class ReservaCreate(BaseModel):
    sala_id: int = Field(gt=0)
    cliente_id: int = Field(gt=0)
    data_inicio: datetime
    data_fim: datetime
    qtd_participantes: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_period(self):
        self.data_inicio = mysql_datetime(self.data_inicio)
        self.data_fim = mysql_datetime(self.data_fim)
        if self.data_fim <= self.data_inicio:
            raise ValueError("data_fim deve ser posterior a data_inicio")
        return self


class ReservaPatch(BaseModel):
    sala_id: int | None = Field(default=None, gt=0)
    cliente_id: int | None = Field(default=None, gt=0)
    data_inicio: datetime | None = None
    data_fim: datetime | None = None
    qtd_participantes: int | None = Field(default=None, gt=0)
    status: StatusReserva | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Campos informados não podem ser nulos")
        for name in ("data_inicio", "data_fim"):
            value = getattr(self, name)
            if value is not None:
                setattr(self, name, mysql_datetime(value))
        return self


class ReservaOut(ReadModel):
    id: int
    sala_id: int
    cliente_id: int
    idempotency_key: str
    data_inicio: datetime
    data_fim: datetime
    qtd_participantes: int
    status: StatusReserva
    created_at: datetime


class ReservaDetalhe(ReservaOut):
    sala: SalaOut
    unidade: UnidadeOut
    cliente: ClienteOut


def patch_values(payload: BaseModel) -> dict[str, Any]:
    return payload.model_dump(exclude_unset=True)
