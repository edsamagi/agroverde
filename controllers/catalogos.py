# Listas fijas del dominio (cultivos, plagas y enfermedades, severidades).
# El controlador las usa para validar y la vista para llenar las listas desplegables.

CULTIVOS = ["Tomate", "Café", "Plátano", "Lulo", "Pimentón", "Papaya",
            "Maracuyá", "Maíz", "Guayaba", "Melón", "Sandía"]
OPCION_OTRO_CULTIVO = "Otro"

# nombre del hallazgo -> tipo (columna tipo_hallazgo de hallazgos_visita)
CATALOGO_HALLAZGOS = {
    "Mildeo velloso": "ENFERMEDAD",
    "Mildeo polvoso": "ENFERMEDAD",
    "Fusarium": "ENFERMEDAD",
    "Antracnosis": "ENFERMEDAD",
    "Roya": "ENFERMEDAD",
    "Manchado del grano": "ENFERMEDAD",
    "Botrytis": "ENFERMEDAD",
    "Gomosis": "ENFERMEDAD",
    "Gota": "ENFERMEDAD",
    "Pythium (complejo de hongos)": "ENFERMEDAD",
    "Phytophthora": "ENFERMEDAD",
    "Alternaria": "ENFERMEDAD",
    "Viruela": "ENFERMEDAD",
    "Trips": "PLAGA",
    "Ácaro": "PLAGA",
    "Áfidos (chupadores)": "PLAGA",
    "Pasador": "PLAGA",
    "Prodiplosis": "PLAGA",
    "Dalbulus (maíz)": "PLAGA",
    "Picudo": "PLAGA",
    "Sinfílidos": "PLAGA",
    "Nematodos": "PLAGA",
    "Broca": "PLAGA",
    "Gusano cogollero": "PLAGA",
}

TIPOS_HALLAZGO = {
    "PLAGA": "Plaga",
    "ENFERMEDAD": "Enfermedad",
    "DEFICIENCIA_NUTRICIONAL": "Deficiencia nutricional",
}

SEVERIDADES = {"BAJO": "Bajo", "MEDIO": "Medio", "ALTO": "Alto", "CRITICO": "Crítico"}

DIAS_ALERTA = 15  # se avisan los seguimientos que vencen en 15 días o menos
