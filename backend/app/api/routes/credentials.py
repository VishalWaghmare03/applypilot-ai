from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.models.audit import AuditLog
from app.models.credential import PortalCredential
from app.models.user import User

router = APIRouter(prefix="/credentials", tags=["credentials"])

VALID_PORTALS = {"naukri", "linkedin", "indeed", "instahyre", "hirist", "wellfound"}


class CredentialIn(BaseModel):
    portal: str
    username: str
    password: str


class CredentialOut(BaseModel):
    id: int
    portal: str
    username: str

    model_config = {"from_attributes": True}


@router.get("", response_model=list[CredentialOut])
def list_credentials(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[PortalCredential]:
    return list(db.scalars(select(PortalCredential).where(PortalCredential.user_id == user.id)))


@router.put("", response_model=CredentialOut)
def upsert_credential(
    payload: CredentialIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PortalCredential:
    if payload.portal not in VALID_PORTALS:
        raise HTTPException(400, f"Unknown portal: {payload.portal}")
    cred = db.scalar(
        select(PortalCredential).where(
            PortalCredential.user_id == user.id, PortalCredential.portal == payload.portal
        )
    )
    if cred:
        cred.username = payload.username
        cred.encrypted_password = encrypt_secret(payload.password)
    else:
        cred = PortalCredential(
            user_id=user.id,
            portal=payload.portal,
            username=payload.username,
            encrypted_password=encrypt_secret(payload.password),
        )
        db.add(cred)
    db.add(
        AuditLog(
            user_id=user.id,
            action="credential.upsert",
            entity="portal_credential",
            entity_id=payload.portal,
        )
    )
    db.commit()
    db.refresh(cred)
    return cred


@router.delete("/{portal}", status_code=204)
def delete_credential(
    portal: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    cred = db.scalar(
        select(PortalCredential).where(
            PortalCredential.user_id == user.id, PortalCredential.portal == portal
        )
    )
    if not cred:
        raise HTTPException(404, "Credential not found")
    db.delete(cred)
    db.commit()
