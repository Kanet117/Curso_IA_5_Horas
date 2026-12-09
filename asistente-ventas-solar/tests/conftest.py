import os
import tempfile

# Base de datos temporal antes de importar los módulos del bot.
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "prueba.db")
