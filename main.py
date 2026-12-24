from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional

from database import SessionLocal, engine, Base
import models, schemas, auth as auth_utils

Base.metadata.create_all(bind=engine)

app = FastAPI(title="КАЙРОС API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Нет токена")
    payload = auth_utils.decode_token(authorization.split(" ", 1)[1])
    if not payload:
        raise HTTPException(401, "Неверный токен")
    user = db.query(models.User).filter_by(id_polzovateli=int(payload.get("sub"))).first()
    if not user:
        raise HTTPException(401, "Пользователь не найден")
    return user

@app.post("/api/register", status_code=201)
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(login=data.login).first():
        raise HTTPException(409, "Логин занят")
    if db.query(models.User).filter_by(pochta=data.pochta).first():
        raise HTTPException(409, "Почта уже используется")
    user = models.User(login=data.login, parol=data.parol, fio=data.fio,
                       telefon=data.telefon, pochta=data.pochta, roli_id=1)
    db.add(user); db.commit(); db.refresh(user)
    return {"id": user.id_polzovateli}

@app.post("/api/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(login=data.login).first()
    if not user or user.parol != data.parol:
        raise HTTPException(401, "Неверный логин или пароль")
    token = auth_utils.create_token({"sub": str(user.id_polzovateli), "role": user.roli_id})
    return {"access_token": token, "token_type": "bearer",
            "user": {"id": user.id_polzovateli, "fio": user.fio, "role_id": user.roli_id}}

@app.get("/api/uslugi")
def uslugi(db: Session = Depends(get_db)):
    return db.query(models.Usluga).all()

@app.get("/api/statusi")
def statusi(db: Session = Depends(get_db)):
    return db.query(models.Status).all()

@app.get("/api/zayavki/my")
def my_zayavki(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Zayavka).filter_by(polzovateli_id=user.id_polzovateli).all()
    result = []
    for r in rows:
        otziv_text = None
        otziv_zvezda = None
        if r.otziv_id:
            o = db.query(models.Otziv).filter_by(id_otziv=r.otziv_id).first()
            if o:
                otziv_text = o.koment
                otziv_zvezda = o.zvezda
        result.append({
            "id_zayavki": r.id_zayavki,
            "usluga": r.usluga.nazvanie,
            "data_nachala": str(r.data_nachala),
            "marshrut": r.marshrut,
            "opisanie_gruza": r.opisanie_gruza,
            "sposob_oplaty": r.sposob_oplaty,
            "status": r.status.status,
            "status_id": r.status_id,
            "otziv": otziv_text,
            "zvezda": otziv_zvezda
        })
    return result

@app.post("/api/zayavki", status_code=201)
def create_zayavka(data: schemas.ZayavkaIn, user: models.User = Depends(current_user),
                   db: Session = Depends(get_db)):
    z = models.Zayavka(uslugi_id=data.uslugi_id, data_nachala=data.data_nachala,
                       marshrut=data.marshrut, opisanie_gruza=data.opisanie_gruza,
                       sposob_oplaty=data.sposob_oplaty, status_id=1,
                       polzovateli_id=user.id_polzovateli)
    db.add(z); db.commit(); db.refresh(z)
    return {"id": z.id_zayavki}

@app.post("/api/otziv", status_code=201)
def add_otziv(data: schemas.OtzivIn, user: models.User = Depends(current_user),
              db: Session = Depends(get_db)):
    o = models.Otziv(koment=data.koment, zvezda=data.zvezda)
    db.add(o); db.commit(); db.refresh(o)
    z = db.query(models.Zayavka).filter_by(id_zayavki=data.zayavka_id).first()
    if z:
        z.otziv_id = o.id_otziv
        db.commit()
    return {"id": o.id_otziv}

@app.get("/api/admin/zayavki")
def admin_zayavki(page: int = 1, limit: int = 3, filter: str = "",
                  user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.roli_id != 2:
        raise HTTPException(403, "Только администратор")
    q = db.query(models.Zayavka)
    if filter:
        q = q.filter(models.Zayavka.status_id == int(filter))
    total = q.count()
    rows = q.order_by(models.Zayavka.id_zayavki.desc()).offset((page-1)*limit).limit(limit).all()
    return {"rows": [{"id": z.id_zayavki, "usluga": z.usluga.nazvanie,
                      "data": str(z.data_nachala), "marshrut": z.marshrut,
                      "opisanie_gruza": z.opisanie_gruza, "sposob_oplaty": z.sposob_oplaty,
                      "user": z.user.fio, "status": z.status.status,
                      "status_id": z.status_id} for z in rows],
            "page": page, "total": total, "totalPages": max(1, (total+limit-1)//limit)}

@app.put("/api/admin/zayavki/{id}/status")
def change_status(id: int, data: schemas.StatusUpdateIn,
                  user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.roli_id != 2:
        raise HTTPException(403, "Только администратор")
    z = db.query(models.Zayavka).filter_by(id_zayavki=id).first()
    if not z:
        raise HTTPException(404, "Заявка не найдена")
    z.status_id = data.status_id
    db.commit()
    return {"updated": id}

@app.get("/")
def index():
    return FileResponse("static/index.html")

app.mount("/static", StaticFiles(directory="static"), name="static")
