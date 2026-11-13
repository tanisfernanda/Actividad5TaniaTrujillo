"""
Módulo Principal de la Aplicación (main.py)
Instancia FastAPI, gestiona CORS, conexión asíncrona y expone el CRUD para Guardería Canina.
"""

from datetime import datetime
from typing import List
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId

from models import EstanciaMascota, EstanciaCreate, EstanciaUpdate
from database import coleccion_estancias, verificar_conexion

# Instancia de FastAPI con metadatos para Swagger UI
app = FastAPI(
    title="API Guardería Canina - SENA ADSO",
    description="API RESTful asíncrona con FastAPI y MongoDB (FARM Stack) - Omar Andres Mayorga Cruz",
    version="1.0.0"
)

# Configuración de Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Evento de inicio del servidor para verificar la conexión a MongoDB
@app.on_event("startup")
async def startup_db_client():
    await verificar_conexion()


# ==========================================
# ENDPOINTS RESTFUL ASÍNCRONOS
# ==========================================

@app.get("/", tags=["Raíz"])
async def root():
    return {
        "mensaje": "Bienvenido a la API Asíncrona de Guardería Canina con MongoDB (SENA ADSO)",
        "aprendiz": "Omar Andres Mayorga Cruz",
        "documentacion": "/docs"
    }


@app.post(
    "/estancias",
    response_model=EstanciaMascota,
    status_code=status.HTTP_201_CREATED,
    tags=["Estancias Caninas"],
    summary="Registrar una nueva estancia en MongoDB"
)
async def create_estancia(estancia_in: EstanciaCreate):
    """
    Guarda una estancia canina de forma asíncrona en la colección 'estancias_caninas':
    - Evita registros duplicados exactos de la misma mascota y propietario (Lanza HTTP 400).
    - Asigna la fecha de ingreso actual.
    """
    estancia_existente = await coleccion_estancias.find_one({
        "mascota": estancia_in.mascota,
        "propietario": estancia_in.propietario
    })
    if estancia_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe una estancia activa para la mascota '{estancia_in.mascota}' del propietario '{estancia_in.propietario}'."
        )

    nueva_estancia = estancia_in.model_dump()
    nueva_estancia["fecha_ingreso"] = datetime.utcnow()

    resultado = await coleccion_estancias.insert_one(nueva_estancia)
    estancia_creada = await coleccion_estancias.find_one({"_id": resultado.inserted_id})
    return estancia_creada


@app.get(
    "/estancias",
    response_model=List[EstanciaMascota],
    status_code=status.HTTP_200_OK,
    tags=["Estancias Caninas"],
    summary="Listar todas las estancias caninas"
)
async def get_estancias():
    """Recupera asíncronamente todos los documentos de la colección en MongoDB."""
    estancias = []
    cursor = coleccion_estancias.find()
    async for documento in cursor:
        estancias.append(documento)
    return estancias


@app.get(
    "/estancias/{id}",
    response_model=EstanciaMascota,
    status_code=status.HTTP_200_OK,
    tags=["Estancias Caninas"],
    summary="Buscar estancia por ObjectId"
)
async def get_estancia_por_id(id: str):
    """Busca una estancia específica por su ObjectId de MongoDB."""
    if not ObjectId.is_valid(id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El formato del ID '{id}' no es un ObjectId válido de MongoDB."
        )

    estancia = await coleccion_estancias.find_one({"_id": ObjectId(id)})
    if estancia:
        return estancia

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"La estancia con ID '{id}' no fue encontrada en la base de datos."
    )


@app.put(
    "/estancias/{id}",
    response_model=EstanciaMascota,
    status_code=status.HTTP_200_OK,
    tags=["Estancias Caninas"],
    summary="Actualizar estado o campos de una estancia"
)
async def update_estancia(id: str, estancia_update: EstanciaUpdate):
    """Actualiza parcialmente los campos de un documento en MongoDB por su _id."""
    if not ObjectId.is_valid(id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El formato del ID '{id}' no es un ObjectId válido."
        )

    datos_a_actualizar = estancia_update.model_dump(exclude_unset=True)

    if len(datos_a_actualizar) >= 1:
        resultado_actualizacion = await coleccion_estancias.update_one(
            {"_id": ObjectId(id)},
            {"$set": datos_a_actualizar}
        )
        if resultado_actualizacion.modified_count == 1 or resultado_actualizacion.matched_count == 1:
            estancia_modificada = await coleccion_estancias.find_one({"_id": ObjectId(id)})
            return estancia_modificada

    estancia_existente = await coleccion_estancias.find_one({"_id": ObjectId(id)})
    if estancia_existente:
        return estancia_existente

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No es posible actualizar. La estancia con ID '{id}' no existe."
    )


@app.delete(
    "/estancias/{id}",
    status_code=status.HTTP_200_OK,
    tags=["Estancias Caninas"],
    summary="Eliminar estancia de MongoDB"
)
async def delete_estancia(id: str):
    """Elimina permanentemente un documento de MongoDB por su ObjectId."""
    if not ObjectId.is_valid(id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El formato del ID '{id}' no es un ObjectId válido."
        )

    resultado_eliminacion = await coleccion_estancias.delete_one({"_id": ObjectId(id)})

    if resultado_eliminacion.deleted_count == 1:
        return {"mensaje": f"Estancia con ID '{id}' eliminada exitosamente de MongoDB."}

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No es posible eliminar. La estancia con ID '{id}' no existe en la base de datos."
    )