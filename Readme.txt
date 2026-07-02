@MontserratHurtado
Enterprise desktop application developed in Python for Dulcería La Cereza.
The system centralizes product pricing and inventory information, provides
role-based access control, supports quotation generation in Excel, and streamlines 
operations across multiple branches.

La Cereza Price Management System is a desktop application developed in Python 
for Dulcería La Cereza, a wholesale candy distributor with multiple branches in 
Aguascalientes, Mexico.

The system was designed to centralize product information and streamline price 
consultation, inventory verification, and quotation generation by connecting 
directly to the company's database.

Different user roles were implemented to provide customized functionality and 
secure access according to each user's responsibilities, including administrators, 
sales staff, branch employees, and customers.

Features
Product search by name, barcode, or product line.
Real-time price consultation by unit, bag, and box.
Inventory verification across multiple branches and the main warehouse.
Role-based authentication and permission management.
Excel quotation generation for customer orders.
Administrative module for user and password management.
Simplified interface designed for branch stores.

Technologies
Python
Firebird Database
Excel Integration
Desktop Application


# Navega a la carpeta donde está tu requirements.txt
cd ruta\a\tu\carpeta

# Instala TODAS las dependencias de una vez:
pip install -r requirements.txt

Problemas con permisos 
# En Windows, quizás necesites:
pip install --user -r requirements.txt

# O como administrador:
pip install -r requirements.txt

crear un venv con la s mismas dependencias 
# Crear nuevo venv
python -m venv nuevo_venv

# Activar
nuevo_venv\Scripts\activate

# Instalar dependencias exactas
pip install -r requirements.txt 

#Base de datos
La base de datos para este proyecto se almacena en el servidor de la dulceria atilano
por lo que para acceder a ella se debe estar conectado al servidor 