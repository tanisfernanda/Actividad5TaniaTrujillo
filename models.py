"""
Módulo de Modelos de Datos (models.py)
Define los esquemas Pydantic v2 y el conversor de ObjectId para la Guardería Canina.
"""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict, GetCoreSchemaHandler
from pydantic_core import core_schema
from bson import ObjectId

class PyObjectId(str):
    """Adaptador personalizado para validar y convertir ObjectId de MongoDB a str en Pydantic v2"""
    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: Any, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.str_schema(),
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(ObjectId),
                core_schema.chain_schema([
                    core_schema.str_schema(),
                    core_schema.no_info_plain_validator_function(cls.validate),
                ]),
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )

    @classmethod
    def validate(cls, v: Any) -> str:
        if isinstance(v, ObjectId):
            return str(v)
        if ObjectId.is_valid(v):
            return str(v)
        raise ValueError("Formato de ObjectId inválido")


class EstanciaBase(BaseModel):
    """Esquema base con los 4 atributos obligatorios para la Guardería Canina"""
    mascota: str = Field(..., min_length=2, max_length=100, description="Nombre de la mascota")
    propietario: str = Field(..., min_length=3, max_length=100, description="Nombre del dueño o propietario")
    dias_estancia: int = Field(..., ge=1, description="Cantidad de días que estará la mascota")
    comida_especial: bool = Field(default=False, description="Indica si requiere dieta o comida especial")


class EstanciaCreate(EstanciaBase):
    """Esquema para la creación de una estancia (POST /estancias)"""
    pass


class EstanciaUpdate(BaseModel):
    """Esquema para actualización parcial (PUT /estancias/{id}) con campos opcionales"""
    mascota: Optional[str] = Field(None, min_length=2, max_length=100)
    propietario: Optional[str] = Field(None, min_length=3, max_length=100)
    dias_estancia: Optional[int] = Field(None, ge=1)
    comida_especial: Optional[bool] = Field(None)


class EstanciaMascota(EstanciaBase):
    """Modelo completo de respuesta que mapea el _id de MongoDB al campo id"""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    fecha_ingreso: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )