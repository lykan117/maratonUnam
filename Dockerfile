# Usa una imagen base oficial de Python
FROM python:3.11-slim

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /usr/src/app

# Instala dependencias del sistema necesarias
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia el archivo de requisitos e instálalos
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo el código de la aplicación
COPY . .

# Expone el puerto donde se ejecutará Flask
EXPOSE 5000

# Define la variable de entorno para que Flask sepa dónde buscar la app
ENV FLASK_APP=app.py

# Comando para correr la aplicación
CMD [ "flask", "run", "--host", "0.0.0.0" ]
