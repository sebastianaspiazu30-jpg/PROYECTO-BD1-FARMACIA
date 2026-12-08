# Farmacia Lauren — Sistema de Gestión

Aplicación de escritorio para administrar ventas, inventario (con control de
vencimiento por lote), compras, proveedores, clientes/fiado, caja, gastos,
reportes, usuarios, auditoría y respaldos.

## Contenido del repositorio

| Carpeta | Contenido |
|---|---|
| [`documentacion/`](documentacion) | Documento del proyecto (Word y PDF): entrevista, análisis, propuesta de la base de datos, diccionario de datos y DER (`DER_Farmacia_Lauren.png`) |
| [`base_de_datos/`](base_de_datos) | Copia de la base de datos SQLite (`farmacia.db`) y su script (`schema.sql`), para abrir con DB Browser for SQLite |
| `data/` | Base de datos que usa la aplicación |
| `database/`, `services/`, `ui/`, `utils/` | Código de la aplicación |

## Requisitos

- Python 3.10 o superior
- Windows o macOS (en Windows se puede generar un `.exe`, ver más abajo)

## Primeros pasos

```bash
python -m venv venv
venv\Scripts\Activate.ps1          # Windows PowerShell
pip install -r requirements.txt
python main.py
```

En **macOS** (Terminal, dentro de la carpeta `farmacia_app`):

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

> No copies la carpeta `venv` a otra carpeta o computadora: guarda rutas
> fijas y deja de funcionar. Bórrala y créala de nuevo.

Si ocurre un error inesperado, la app muestra un aviso (sin cerrarse) y
guarda el detalle en `data/errores.log`.

Usuario inicial: `admin` / `admin123` — **cámbiala** desde
Usuarios → Cambiar contraseña apenas puedas entrar.

## Estructura del proyecto

```
farmacia_app/
├── main.py                  Punto de entrada
├── config.py                Rutas, constantes, roles
├── requirements.txt
├── database/
│   ├── connection.py        Conexión SQLite centralizada
│   ├── schema.sql            Definición de las 18 tablas
│   └── migrations.py         Crea tablas + admin inicial
├── services/                 Toda la lógica de negocio (sin GUI)
│   ├── auth_service.py
│   ├── productos_service.py
│   ├── inventario_service.py
│   ├── proveedores_service.py
│   ├── compras_service.py
│   ├── ventas_service.py      <- PEPS, fiado, todo el motor de venta
│   ├── clientes_service.py
│   ├── caja_service.py
│   ├── gastos_service.py
│   ├── reportes_service.py
│   ├── usuarios_service.py
│   ├── auditoria_service.py
│   └── backup_service.py
├── ui/                        Todas las pantallas (CustomTkinter)
├── utils/
│   ├── seguridad.py            Hash de contraseñas (PBKDF2)
│   ├── permisos.py              Verificación real de roles
│   ├── validaciones.py
│   ├── exportar.py               CSV / Excel / PDF
│   └── fechas.py
├── data/farmacia.db            Se crea solo al primer arranque
└── backups/                    Respaldos manuales
```

## Cómo generar el `.exe` (Etapa 10)

1. Asegúrate de que la app corre bien con `python main.py` primero.
2. Con el entorno virtual activado:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name FarmaciaLauren ^
    --add-data "database/schema.sql;database" ^
    main.py
```

- `--onefile`: un solo `.exe` (más simple de compartir, arranca un poco
  más lento porque se descomprime a una carpeta temporal cada vez).
- `--windowed`: no abre una consola negra detrás de la ventana.
- `--add-data "database/schema.sql;database"`: **importante**, el
  script de migraciones necesita ese archivo `.sql` incluso empaquetado.

3. El ejecutable queda en `dist/FarmaciaLauren.exe`.
4. Cópialo (junto con una carpeta `data/` vacía al lado, o déjalo que la
   cree solo) a la PC donde lo vayas a instalar definitivamente.

### Nota sobre la base de datos y el `.exe`

Cuando corres el `.exe`, `data/farmacia.db` se crea **junto al
ejecutable**, no dentro del paquete temporal de PyInstaller — así que tus
datos persisten entre una ejecución y otra sin problema.

## Checklist de pruebas antes de entregar (Etapa 10)

- [ ] Login con admin y con un usuario empleado (verificar que el
      empleado NO ve los módulos administrativos)
- [ ] Crear producto → registrar entrada con vencimiento → aparece en
      Inventario y en "Próximos a vencer" si corresponde
- [ ] Compra con varias líneas → genera lotes → sube el stock
- [ ] Venta que reparte entre dos lotes (PEPS) → revisar el detalle
- [ ] Venta fiada → aparece en Clientes → pagar el crédito
- [ ] Abrir caja → vender → cerrar caja → revisar la diferencia
- [ ] Registrar un gasto → aparece reflejado en caja y en Reportes
- [ ] Generar cada uno de los 10 reportes y exportar al menos uno a
      Excel y otro a PDF
- [ ] Crear un respaldo, y restaurarlo (probar en una copia de la app,
      no en la base de datos real de producción)
- [ ] Revisar Auditoría: que las acciones importantes queden anotadas
