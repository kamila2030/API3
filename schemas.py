from pydantic import BaseModel, EmailStr, field_validator
from datetime import date
import re

class RegisterIn(BaseModel):
    login: str
    parol: str
    fio: str
    telefon: str
    pochta: EmailStr

    @field_validator("login")
    @classmethod
    def check_login(cls, v):
        if not re.fullmatch(r"[a-zA-Z0-9]{6,}", v):
            raise ValueError("Логин: латиница и цифры, не менее 6 символов")
        return v

    @field_validator("parol")
    @classmethod
    def check_parol(cls, v):
        if len(v) < 8:
            raise ValueError("Пароль: минимум 8 символов")
        return v

    @field_validator("fio")
    @classmethod
    def check_fio(cls, v):
        if not re.fullmatch(r"[А-Яа-яЁё\s]+", v):
            raise ValueError("ФИО: только кириллица и пробелы")
        return v

    @field_validator("telefon")
    @classmethod
    def check_telefon(cls, v):
        if not re.fullmatch(r"8\(\d{3}\)\d{3}-\d{2}-\d{2}", v):
            raise ValueError("Телефон: формат 8(XXX)XXX-XX-XX")
        return v

    @field_validator("pochta")
    @classmethod
    def check_pochta(cls, v):
        if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", str(v)):
            raise ValueError("Email: только латиница, формат name@domain.tld")
        return v

class LoginIn(BaseModel):
    login: str
    parol: str

class ZayavkaIn(BaseModel):
    uslugi_id: int
    data_nachala: date
    marshrut: str = ""
    opisanie_gruza: str = ""
    sposob_oplaty: str = ""

class StatusUpdateIn(BaseModel):
    status_id: int

class OtzivIn(BaseModel):
    zayavka_id: int
    koment: str
    zvezda: int
