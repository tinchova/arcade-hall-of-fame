# Integración con ES-DE como protector de pantalla

**Estado:** camino A instalado en la iMac el 2026-11-25: LaunchAgent cargado e imágenes generadas en `~/Library/Application Support/arcade-hall-of-fame/protector`. La configuración de ES-DE se cambia desde su menú (ES-DE estaba abierto y pisa `es_settings.xml` al salir); hay una copia previa en `~/ES-DE/settings/es_settings.xml.bak-20261125-214536`.

**Actualización del 2026-11-26:** destacados con marquee y captura, pantallas OTROS RÉCORDS y QR al final; LaunchAgent reinstalado con `WEB_PUERTO=47474` (ahora también corre a diario a las 6) y el de la página web reiniciado para que regenere con el código nuevo. Las imágenes escaladas quedan en `~/Library/Application Support/arcade-hall-of-fame/cache-medios` (se pueden borrar: se rehacen solas).

## Sistema "Otros" en ES-DE

`contrib/macos/instalar_esde.sh` agrega un sistema propio, "Otros", con dos entradas que se eligen como un juego más: "Salón de la Fama" abre la página web (alias y nombres, ver el README) y "Apagar la Mac" apaga la Mac. Hasta el 2026-11-27 el sistema se llamaba "Salón de la Fama" y tenía una sola entrada, "Poner nombres". Cómo lo resuelve ES-DE 3.0.2 en macOS:

- Los sistemas propios van en `~/ES-DE/custom_systems/es_systems.xml`, con el mismo formato que el `es_systems.xml` incluido (`<systemList><system>...`). ES-DE los lee al arrancar, junto con los suyos; un sistema solo aparece si su carpeta tiene al menos una entrada con la extensión indicada.
- El sistema: `name` `salondelafama` (se dejó el nombre interno de antes: de él dependen la carpeta de ROMs, el gamelist, los medios y la carpeta del tema), `fullname` "Otros", `path` `%ROMPATH%/salondelafama` (`ROMDirectory` vacío en `es_settings.xml`, así que `~/ROMs/salondelafama`), `extension` `.sh` y `command` `%EMULATOR_OS-SHELL% %ROM%`, igual que el sistema `ports` incluido (`OS-SHELL` es `zsh` o `bash`). `theme` `salondelafama` no existe en Linear: ES-DE muestra el nombre del sistema como texto. En el tema linear-arcade de la iMac tiene logo ("OTROS" con la tipografía pixel 5x7 del proyecto), arte del carrusel (un engranaje pixel) y color propios; ver `README-linear-arcade.md` en el tema.
- La entrada `Salón de la Fama.sh` (antes `Poner nombres.sh`) abre Firefox en modo kiosco (`--kiosk`, pantalla completa sin barras) con un perfil propio (`~/Library/Application Support/arcade-hall-of-fame/firefox`, `--no-remote`), para no mezclarse con un Firefox ya abierto ni mostrar las pantallas de bienvenida. Sin `%RUNINBACKGROUND%`, ES-DE espera a que el comando termine y después vuelve a su pantalla: al cerrar Firefox con Cmd+Q se vuelve a ES-DE.
- ES-DE 3.0.2 en macOS lanza el comando con `popen` (agregando `2>&1`) y lee su salida hasta que se cierra; recién entonces vuelve. Si algún proceso que deja Firefox al salir (el `pingsender` de la telemetría, el `crashhelper`) hereda esa salida, ES-DE queda esperando y parece trancado (pasó el 2026-11-26: el registro muestra el lanzamiento y nunca la vuelta). Por eso la entrada ejecuta Firefox con la entrada y las salidas en `/dev/null`, apaga la telemetría y el `pingsender` en el `user.js` del perfil propio y, al terminar, le devuelve el foco a ES-DE con `open -a ES-DE` (si había otro Firefox abierto, macOS podía activar ese al cerrar el kiosco). `--no-remote` con `--profile` abre una instancia aparte aunque el Firefox normal esté abierto.
- Segunda trabada (2026-11-26, 18:23): había un Firefox normal reabierto por macOS al iniciar sesión ("Volver a abrir ventanas al iniciar sesión", `TALAppsToRelaunchAtLogin` en `~/Library/Preferences/ByHost/com.apple.loginwindow.*.plist`), que además quedó **detenido** (estado `T` en `ps`, sin tiempo de CPU, "Application is stopped" en `lsappinfo`). El Firefox del kiosco sí arrancó (el perfil propio muestra el arranque a las 18:23:12 y un cierre normal a las 18:25:32), pero no pasó al frente: quedó detrás de ES-DE y ES-DE, esperando, parecía colgado. Por eso la entrada ahora:
  - Lanza Firefox con `open -n -W -a Firefox --args --foreground --kiosk --no-remote --profile <perfil> <url>`: `-n` abre una instancia nueva por LaunchServices (que la trae al frente aunque haya otro Firefox, incluso uno detenido; sin `-n`, `open` le hablaría a ese), `-W` espera a que se cierre y `--foreground` hace que Firefox se active solo. Probado en la iMac con `--headless`: `open` vuelve cuando se cierra esa instancia.
  - Tiene un corte de seguridad: si en 30 segundos (`ESPERA=segundos` para cambiarlo) el Firefox del salón no arrancó o no es la aplicación al frente (`lsappinfo front`), lo cierra y vuelve a ES-DE.
  - Si quedó abierto un Firefox con el perfil del salón (perfil tomado: el nuevo mostraría "Firefox ya está abierto" detrás de ES-DE), lo cierra antes de lanzar.
  - Al final sigue con `open -a ES-DE`. Cada paso queda en `~/Library/Logs/arcade-hall-of-fame-esde.log` (lanzamiento, al frente a los N segundos, cerrado, o el corte).
  - El Firefox normal no se toca. Para que no se reabra al iniciar sesión: al apagar o cerrar sesión, desmarcar "Volver a abrir ventanas al iniciar sesión" (macOS recuerda la elección), o cerrar Firefox con Cmd+Q antes de apagar. Lo de Firefox mismo (Ajustes → General → "Abrir ventanas y pestañas anteriores") no influye en que se abra: solo en qué muestra.
- Se eligió Firefox en lugar de una ventana Tk propia: la página ya existe para el celular, se escribe con el teclado y Firefox maneja su pantalla completa sin crear un espacio aparte en el modo kiosco.
- La entrada `Apagar la Mac.sh` apaga con `osascript -e 'tell application "loginwindow" to «event aevtrsdn»'` (el "apagar" de macOS sin el diálogo de confirmación; no necesita sudo y las aplicaciones, ES-DE incluido, se cierran en orden). Si loginwindow falla (el 2026-12-05 devolvió el error -1708), usa `tell application "System Events" to shut down`; los dos intentos quedan en `~/Library/Logs/arcade-hall-of-fame-esde.log`. Como en el gabinete solo hay joystick, la confirmación es elegirla **dos veces en 15 segundos**:
  - La primera vez guarda la hora en `~/Library/Application Support/arcade-hall-of-fame/apagar.marca`, avisa y termina enseguida: ES-DE vuelve a su lista con el cursor en la misma entrada. La segunda vez, si la marca tiene 15 segundos o menos, la borra y apaga. Si no, la marca vence sola (cada vez que se elige se borra y se vuelve a evaluar).
  - El aviso es una notificación de macOS (`display notification`, título "¿Apagar la Mac?", con sonido). Corre en segundo plano con la entrada y las salidas en `/dev/null`, así ES-DE no espera (lee la salida del comando hasta que se cierra). Si la notificación no se ve (por ejemplo, con No molestar), no se traba nada. La voz (`say`) es opcional: variable VOZ en el script, vacía por defecto.
  - Se descartó `display dialog ... giving up after`: el diálogo le saca el foco a ES-DE (con SDL, ES-DE deja de recibir el joystick mientras no está al frente), no se puede contestar sin mouse ni teclado y, al cerrarse, hay que devolverle el foco a ES-DE.
  - Las notificaciones de `osascript` salen a nombre de Script Editor; en la iMac (macOS 10.15.8) quedaron permitidas, estilo banner, al primer uso. El banner flota sobre las ventanas comunes; no se pudo comprobar mirando la pantalla con ES-DE abierto, por eso también la voz.
  - `sh "Apagar la Mac.sh" --prueba` dice qué haría (primera vez o confirmado) sin avisar ni apagar. Cada paso queda en `~/Library/Logs/arcade-hall-of-fame-esde.log`.
- Imágenes de las entradas: ES-DE no usa las rutas de imagen de `gamelist.xml`, solo `downloaded_media/<sistema>/<tipo>/<archivo sin extensión>.png`. El instalador copia `contrib/esde/medios/*.png` (la tarjeta del salón con la corona y una con un botón de apagado pixel) a `miximages`, `screenshots` y `covers`: según la variante, el tema pide uno u otro tipo (la lista, la imagen de juego; el carrusel, la tapa). Las genera `contrib/esde/generar_otros.py` (Pillow), a partir del arte del carrusel del tema; el mismo script genera el logo y el arte de "Otros".

## Imagen con el QR de la página

Si la página web está instalada (`instalar_web.sh` reinstala el protector con `WEB_PUERTO=47474`), el protector agrega una imagen con el QR de la dirección actual (`http://<IP>:47474/`), solo mientras haya récords sin nombre (los de `sin-nombre`, por ejemplo un récord nuevo de Ms. Pac-Man, que no guarda iniciales): título "RECORD SIN NOMBRE" (o "RECORDS"), los primeros tres récords con su puntuación y `+N`, y abajo "ESCANEA PARA PONER TU NOMBRE" con la dirección. Los récords con iniciales no cuentan. Si todos tienen nombre, `hof-web.png` no se genera y se trata como sobrante (regla de abajo). En la página el QR está siempre. La IP se detecta en cada generación: si la Mac cambia de red, la imagen se regenera en el siguiente escaneo.

## Apagar la pantalla sin uso

Con ES-DE abierto, macOS nunca apaga la pantalla: ES-DE tiene la aserción `PreventUserIdleDisplaySleep` ("ES-DE using SDL_DisableScreenSaver", visible con `pmset -g assertions`), `coreaudiod` impide el reposo y en la iMac `pmset sleep` es 0. La pantalla queda encendida día y noche y la Mac se calienta.

`contrib/macos/apagar_pantalla.sh` apaga **solo la pantalla** con `pmset displaysleepnow` (no necesita sudo) cuando pasan 30 minutos sin teclado ni mouse. La Mac no se suspende: la página web y Tailscale siguen respondiendo. Cualquier tecla o movimiento del mouse la vuelve a encender.

- Lee el tiempo sin uso de `HIDIdleTime` (`ioreg -c IOHIDSystem`, en nanosegundos). Las aserciones de ES-DE no lo reinician; solo lo reinicia el uso real.
- Apaga una vez por período sin uso: guarda la hora del apagado en `~/Library/Application Support/arcade-hall-of-fame/apagar_pantalla.estado` y no vuelve a apagar hasta que haya uso y pase otro período completo. Así, si la pantalla se enciende sin tocar nada, no se apaga cada minuto.
- Con un juego abierto no apaga la pantalla, aunque pasen los 30 minutos: mientras corra RetroArch (`pgrep -x RetroArch`; otros procesos con `JUEGOS="RetroArch otro"`), no hace nada y el registro lo anota una vez ("juego abierto (RetroArch), no se apaga"). Al cerrar el juego, el tiempo sin uso se cuenta desde el cierre, así que no se apaga enseguida. Sirve también para mandos que macOS no cuente como uso.
- `--prueba` solo informa qué haría, sin apagar ni guardar nada: sirve para probar la lógica con un umbral corto (`contrib/macos/apagar_pantalla.sh --prueba 5`).
- Joysticks: `HIDIdleTime` cuenta los eventos que macOS trata como actividad del usuario. Con los dos joysticks "Lion King" (página HID 1, uso 4, sin controlador) se comprobó el 2026-11-26 en macOS 10.15 que **sí** lo reinician: con `contrib/macos/probar_joystick.sh`, los segundos sin uso volvían a cero en el mismo momento en que llegaba cada botón o movimiento de la cruz, de cualquiera de los dos joysticks, sin tocar teclado ni mouse, y volvían a contar al soltarlo. Jugando o navegando ES-DE solo con el joystick, la pantalla no se apaga. Para otro mando, repetir la prueba con ese script.

Instalación (LaunchAgent `com.arcade-hall-of-fame.pantalla`, que corre el script cada 60 segundos):

```sh
~/arcade-hall-of-fame/contrib/macos/instalar_apagar_pantalla.sh
# otro tiempo, en segundos:
APAGAR_TRAS=3600 ~/arcade-hall-of-fame/contrib/macos/instalar_apagar_pantalla.sh
# para quitarlo:
~/arcade-hall-of-fame/contrib/macos/instalar_apagar_pantalla.sh --desinstalar
```

El registro (`~/Library/Logs/arcade-hall-of-fame-pantalla.log`) anota solo los apagados y los períodos en que no apagó por un juego abierto.

## Joysticks

En la iMac hay dos joysticks USB genéricos "Lion King" (Microntek "USB Joystick", DragonRise, VID `0x0079`, PID `0x0006`, página HID 1, uso 4). SDL los ve como 4 ejes, 12 botones y 1 hat, GUID `0300be79790000000600000007010000`. Arreglado el 2026-11-26.

**Problema 1: ES-DE se caía.** Con los joysticks conectados, ES-DE (SDL 2.30.2) se caía al arrancar o al llegar datos del joystick, con EXC_BAD_ACCESS o SIGILL en `hid_report_callback`, dentro de libSDL2. Causa: SDL trata el vendor DragonRise como posible mando de PlayStation (`HIDAPI_SupportsPlaystationDetection` en `SDL_hidapijoystick.c`). Para averiguarlo abre el dispositivo con su hidapi (`src/hidapi/mac/hid.c`), le manda reportes de prueba y lo cierra. Al cerrarlo, `hid_close` vuelve a programar el dispositivo en el run loop principal, y macOS sigue llamando al callback de reportes con el `hid_device` ya liberado: es un use-after-free. Los registros de los crashes muestran basura en la lista de reportes (`rax = "perclass"` en ASCII) y un heap corrompido en `calloc`. SDL 2.32.x tiene el mismo código: sigue haciendo la sonda para DragonRise y `hid_close` solo cambió en un detalle. No encontré un arreglo publicado, así que **no** se cambió la libSDL2 (la original 2.30.2 sigue en uso).

Arreglo: el hint `SDL_HIDAPI_IGNORE_DEVICES=0x0079/0x0006` hace que el hidapi de SDL no enumere ni abra esos joysticks. Igual funcionan por el driver IOKit de SDL. Los demás mandos siguen usando HIDAPI. El hint se pasa con `LSEnvironment` en `/Applications/ES-DE.app/Contents/Info.plist`, que llega al abrir ES-DE desde Finder, el Dock, `open -a` o los ítems de inicio de sesión. La app no está firmada, así que editar el plist no rompe ninguna firma. Después se registra de nuevo con `lsregister -f /Applications/ES-DE.app`. `launchctl setenv` no sirvió (crash 204944). Abrir ES-DE desde una sesión SSH tampoco sirve para probar: usar `open -a` desde SSH, que lo abre en la sesión gráfica. Para comprobar que la variable le llegó: `ps eww -p $(pgrep -x ES-DE) | tr ' ' '\n' | grep SDL_`.

**Si se recompila o reinstala ES-DE, el `Info.plist` se pisa y hay que volver a agregarlo:**

```sh
P=/Applications/ES-DE.app/Contents/Info.plist
/usr/libexec/PlistBuddy -c "Add :LSEnvironment dict" -c "Add :LSEnvironment:SDL_HIDAPI_IGNORE_DEVICES string 0x0079/0x0006" "$P"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f /Applications/ES-DE.app
```

**Problema 2: ES-DE no los reconocía.** ES-DE usa solo la API GameController de SDL y no tiene en cuenta los joysticks sin mapeo (`SDL_IsGameController`). SDL 2.30.2 no trae un mapeo para este GUID en macOS. Se creó `~/ES-DE/controllers/es_controller_mappings.cfg`, una copia del archivo de ejemplo de la app más la línea de la entrada "Marvo GT-004" de SDL_GameControllerDB (mismo GUID sin CRC, `03000000790000000600000007010000`, misma cantidad de botones y ejes), con el nombre "Lion King USB Joystick". El stick está mapeado como hat (dpad) y como ejes 0/1, porque no se sabe cuál de los dos usa. Con eso el log dice `Loaded 1 controller mapping` y `Added controller with default configuration: "Lion King USB Joystick"` dos veces (instance ID 0 y 1).

Falta la configuración de botones, que hace Nico frente a la Mac: en ES-DE, menú → INPUT DEVICE SETTINGS → CONFIGURE KEYBOARD AND CONTROLLERS, apretando los botones de cada joystick. Si un botón queda mal en el mapeo de SDL (por ejemplo, si el stick no mueve el cursor), se corrige en la línea del `.cfg`.

Para diagnosticar: en `~/joytest/` de la iMac hay dos programas chicos (`joytest`, `gc`) que cargan la misma libSDL2 de ES-DE y muestran los joysticks que ve SDL, su GUID y si tienen mapeo. Usarlos con `SDL_HIDAPI_IGNORE_DEVICES=0x0079/0x0006` delante.

**RetroArch** (1.22.2) no usa SDL para los mandos: `input_joypad_driver = "hid"` (IOHIDManager), así que no le afecta el crash. Antes, al no coincidir el nombre, la autoconfiguración elegía por VID/PID `autoconfig/hid/Retrolink_N64_USB_Controller.cfg` (otro mando con el mismo VID/PID; también existe `DragonRise_ZeroDelay.cfg`). Ahora hay un perfil propio, `contrib/retroarch/autoconfig/hid/USB_Joystick_0079_0006.cfg`, copiado a `autoconfig/hid/` de RetroArch, que coincide también por nombre y gana (`[Autoconf] Lion King USB Joystick configured in port 1` y `port 2`). Botones, atajos, remaps de carreras y el problema del orden jugador 1 / jugador 2 (RetroArch los numera al azar en cada apertura): ver [JOYSTICK.md](JOYSTICK.md). Copias de lo que se tocó: `~/backups/retroarch-joystick-20261126/`. El 2026-11-27 se vio que ese perfil no alcanzaba: RetroArch trata 0079:0006 con un driver interno ("DragonRise ZeroDelay Encoder") que no da las palancas; se parcheó el binario con `contrib/macos/parchear_retroarch.sh` (ver [JOYSTICK.md](JOYSTICK.md), sección RetroArch y el driver DragonRise). Copias: `~/backups/RetroArch-original-20261127-115756.app` y `~/backups/retroarch-parche-20261127-115756/`.

Copias y cómo volver atrás: `~/backups/esde-joystick-20261126/` tiene el `Info.plist` y la `libSDL2-2.0.0.dylib` originales y el `es_log.txt` de antes. Para deshacer: copiar ese `Info.plist` sobre el de la app y correr `lsregister -f`; borrar `~/ES-DE/controllers/es_controller_mappings.cfg`.

## Volver atrás en la iMac

**Página web y sistema "Salón de la Fama"**, instalados en la iMac el 2026-11-26: LaunchAgent `com.arcade-hall-of-fame.web` (puerto 47474, `http://Arcade.local:47474/` o `http://192.168.1.10:47474/`), protector reinstalado con `WEB_PUERTO=47474` (imagen del QR) y el sistema en `~/ES-DE/custom_systems/es_systems.xml` con la entrada `~/ROMs/salondelafama/Poner nombres.sh`. El 2026-11-27 pasó a llamarse "Otros", con las entradas `Salón de la Fama.sh` y `Apagar la Mac.sh`, imágenes en `~/ES-DE/downloaded_media/salondelafama` y logo, arte y descripción nuevos en el tema; copia de todo lo de antes (es_systems.xml, scripts, gamelist y archivos del tema) en `~/backups/esde-otros-20261127-123841/`. Antes no existía ningún `es_systems.xml` propio (la carpeta `custom_systems` estaba vacía), así que no hubo nada que copiar; `es_settings.xml` no se tocó. Para que aparezca el sistema hay que reiniciar ES-DE.

Para quitarlo: `contrib/macos/instalar_esde.sh --desinstalar` (deja una copia del `es_systems.xml` antes de editarlo; o borrar el archivo, que solo tiene este sistema), `contrib/macos/instalar_web.sh --desinstalar` y, para sacar el QR de las imágenes, `contrib/macos/instalar_protector.sh`.


1. Quitar el LaunchAgent: `~/arcade-hall-of-fame/contrib/macos/instalar_protector.sh --desinstalar`.
2. Restaurar la configuración de ES-DE **con ES-DE cerrado** (si está abierto, la pisa al salir): `cp -p ~/ES-DE/settings/es_settings.xml.bak-20261125-214536 ~/ES-DE/settings/es_settings.xml`. Alternativa sin cerrar ES-DE: en el menú, SCREENSAVER TYPE → VIDEO y USE CUSTOM IMAGES desactivado.
3. Opcional: borrar la carpeta de imágenes `~/Library/Application Support/arcade-hall-of-fame/protector` y el registro `~/Library/Logs/arcade-hall-of-fame-protector.log`.

## Instalación (cuando el usuario lo confirme)

1. Generar y probar las imágenes, e instalar el LaunchAgent (desde la carpeta del repositorio clonado):

   ```sh
   contrib/macos/instalar_protector.sh
   ```

   El script verifica las rutas, corre una generación de prueba, completa la plantilla `contrib/macos/com.arcade-hall-of-fame.protector.plist.in`, la valida con `plutil` y la carga con `launchctl`. Las rutas se pueden cambiar con las variables `PYTHON`, `PARTIDAS`, `HISCORE_DAT`, `GAMELIST` y `SALIDA`. Las imágenes quedan por defecto en `~/Library/Application Support/arcade-hall-of-fame/protector` y el registro en `~/Library/Logs/arcade-hall-of-fame-protector.log`.

2. En ES-DE, en la configuración del protector de pantalla: tipo SLIDESHOW, USE CUSTOM IMAGES activado y CUSTOM IMAGE DIRECTORY apuntando a la carpeta de imágenes.

Para quitarlo: `contrib/macos/instalar_protector.sh --desinstalar` y volver a elegir el protector de video en ES-DE.

### Cuándo se regeneran las imágenes

- launchd ejecuta el comando al iniciar sesión, cada vez que cambia algo en la carpeta de partidas de FBNeo (`WatchPaths`), es decir, cuando FBNeo guarda un `.hi`, y una vez por día a las 6 (`StartCalendarInterval`; si la Mac está dormida, al despertar). La ejecución diaria es para que venzan los destacados por récord nuevo y roten los mosaicos (ver "Rotación de pantallas" en el README): el día forma parte del estado, y aun así solo se reescriben las imágenes que cambian.
- El comando escanea y compara el estado de los datos con el de la generación anterior (última tabla registrada, tabla vigente de cada juego, opciones y fecha del `gamelist.xml`). Si no cambió nada, termina sin armar ni escribir imágenes.
- Los marquees y capturas se leen de los medios de ES-DE (`~/ES-DE/downloaded_media/fbneo/...`) y entran en la huella de cada pantalla por ruta, tamaño y fecha: si ES-DE baja otra imagen, esa pantalla se reescribe en la siguiente generación que arme las pantallas (a más tardar, la del día siguiente).
- Si algo cambió, solo reescribe las pantallas cuyo contenido cambió. Escribe con un nombre temporal (`.part`) y renombra al terminar, y no toca otros archivos de la carpeta. Cada pantalla tiene un nombre fijo, sin número de orden (`hof-ranking.png`, `hof-ranking-2.png` si el ranking ocupa dos páginas, `hof-records.png`, `hof-juego-<zip>.png`, `hof-mosaico-<n>.png`, `hof-web.png`): el slideshow de ES-DE elige al azar (ver abajo), así que el orden no importa y un cambio de orden no deja archivos de más. Sobra una imagen cuando una pantalla deja de mostrarse (por ejemplo, un juego que deja de ser destacado). Si ES-DE no está abierto (`pgrep -x ES-DE`), se borra enseguida. Si está abierto, no se puede saber si su protector está en pantalla con esa imagen en la lista (borrarla mostraría negro en su turno): queda como está, sin reescribirla (no repite el ranking), anotada como relleno en el manifiesto con la hora, y se borra en la primera generación que ocurra más de 10 minutos después, aunque los datos no hayan cambiado. Así queda a lo sumo un archivo por pantalla que sobra. `protector --compactar` las borra ya (usarlo con el protector de ES-DE cerrado). Los archivos del formato anterior, numerados (`hof-003-juego-x.png`), se tratan como relleno con la misma regla.
- Poner nombre a un récord (`nombrar`) no toca la carpeta de partidas, así que launchd no se entera: por eso `nombrar` regenera las imágenes al terminar, con las opciones que el comando `protector` guarda en su manifiesto (`.hof-protector.json`).
- ES-DE 3.0.2 arma la lista de imágenes cada vez que se activa el protector (`Screensaver::startScreensaver(true)` llama a `generateCustomImageList`) y, mientras el protector sigue activo, rota sobre esa lista. Elige al azar sin repetir hasta completar la vuelta (`pickRandomCustomImage`: `std::mt19937` sobre lo que queda de la lista, y saca la elegida); al terminar, recarga la lista entera. Por eso cada copia de más de una pantalla multiplica sus apariciones. Si una imagen de la lista se borra en ese rato, `ImageComponent::setImage` no encuentra el archivo, deja la imagen sin textura y se ve la pantalla negra en su turno, sin aviso en `es_log.txt`, hasta que el protector se cierra y vuelve a activarse. Una imagen nueva no aparece hasta la siguiente activación; una reescrita se ve bien. Pasa solo si se borra una imagen con el protector de ES-DE en pantalla (por ejemplo, un juego que deja de mostrarse); de ahí la regla del relleno de arriba.
- La línea de estado de las imágenes muestra la fecha del último cambio, no la del último escaneo, para que las imágenes no cambien solo porque pasó el tiempo.

Evaluación del 2026-11-25, hecha en modo lectura sobre la iMac: ES-DE 3.0.2, `es_settings.xml`, carpeta `~/ES-DE` y la aplicación. No se cambió nada.

## Lo que hay hoy

- Protector activo: `ScreensaverType = video`, se activa a los 5 minutos (`ScreensaverTimer = 300000`).
- Opciones del slideshow presentes en 3.0.2: `ScreensaverSlideshowCustomImages` (hoy `false`), `ScreensaverSlideshowCustomDir` (vacío: usa `~/ES-DE/screensavers/custom_slideshow`, que existe y está vacía), `ScreensaverSlideshowRecurse`, `ScreensaverSwapImageTimeout` (10 s), `ScreensaverSlideshowScanlines` y `ScreensaverStretchImages`. En el menú aparecen como USE CUSTOM IMAGES, CUSTOM IMAGE DIRECTORY y CUSTOM IMAGE DIRECTORY RECURSIVE SEARCH.
- Scripts de eventos: `CustomEventScripts = false`; `~/ES-DE/scripts` está vacía. El binario incluye los eventos `startup`, `game-start`, `screensaver-start`, `screensaver-end`, `settings-changed`, `theme-changed`, `controls-changed`, `config-changed` y `reboot`. `game-end` figura en la documentación de ES-DE, pero no aparece como texto en el binario; hay que confirmarlo antes de depender de él.
- Pantalla: 1920 x 1080.

## Camino A (recomendado): slideshow de ES-DE con imágenes propias

La aplicación genera un PNG por pantalla (ranking, últimos récords y cada juego) a 1920 x 1080 en una carpeta, y el slideshow de ES-DE las muestra. ES-DE sigue manejando la pantalla, el teclado y la salida del protector: no hay ventanas compitiendo por el foco ni por el modo de pantalla completa de macOS. La generación de PNG no usa Tk; ya existe (`pantalla --capturas`) y tarda alrededor de un segundo.

Cambios en la configuración del usuario (desde el menú de ES-DE, Configuración de interfaz → Protector de pantalla):

1. Tipo de protector: SLIDESHOW (hoy es VIDEO; se dejaría de ver el protector de videos).
2. USE CUSTOM IMAGES: activado.
3. CUSTOM IMAGE DIRECTORY: una carpeta propia, por ejemplo `~/Library/Application Support/arcade-hall-of-fame/protector`, o la de ES-DE por defecto.
4. Cambio de imagen: 8 a 10 segundos (hoy, 10).
5. Líneas de barrido del slideshow: desactivadas (la imagen ya las trae) y estirar imágenes: desactivado.

Para mantener las imágenes al día se eligió un `LaunchAgent` con `WatchPaths` sobre la carpeta de partidas: no activa `CustomEventScripts` ni toca ES-DE (ver "Cuándo se regeneran las imágenes").

La generación escribe en archivos temporales y los renombra al terminar, para que ES-DE nunca lea una imagen a medio escribir, y borra las imágenes de juegos que ya no estén. Pendiente de comprobar en la iMac: que ES-DE relea la carpeta cada vez que arranca el protector, y en qué orden muestra las imágenes (si es aleatorio, el ranking puede aparecer en cualquier momento).

## Camino B: abrir la aplicación desde `screensaver-start`

Con `CustomEventScripts` activado, un script en `screensaver-start/` abriría la ventana Tk a pantalla completa y uno en `screensaver-end/` la cerraría. Problemas:

- En macOS, la pantalla completa de Tk crea su propio espacio, con la animación de cambio; queda por encima o por debajo de la ventana SDL de ES-DE según el foco.
- La tecla que despierta al usuario la recibe nuestra ventana, no ES-DE: el protector de ES-DE no termina y `screensaver-end` no se dispara. La aplicación tendría que cerrarse sola ante cualquier tecla, y ES-DE seguiría en su protector hasta otra pulsación.
- ES-DE espera a que terminen los scripts; habría que lanzar la aplicación en segundo plano.

Es más frágil y no aporta nada visible que A no tenga, salvo la animación de filas.

## Combinar con el tema de ES-DE

Pospuesto: Linear es el tema por defecto de ES-DE y el usuario todavía no eligió el suyo. Por ahora queda solo el estilo arcade. Lo que sigue documenta lo evaluado.

Tema activo: **Linear** (`linear-es-de`), incluido en ES-DE, en modo oscuro (`ThemeColorScheme = dark`) y variante con lista de texto y videos. Licencia MIT (Leon Styhre, Weestuarty); se basa en ESonline. Paleta del esquema oscuro: fondo `#373737`, texto principal `#FAFAFA`, secundario `#C2C2C2`, panel de datos `#303030`, etiquetas `#ABABAB` y barra de ayuda negra. Fuentes: Gilroy Light (títulos) y Oxygen Regular (texto).

- La licencia MIT cubre los archivos del tema; las fuentes tienen la suya. Oxygen es SIL OFL. Para Gilroy Light no hay licencia en el tema ni en `licenses/` de ES-DE, y Gilroy es una familia comercial: no conviene usarla.
- Tk no carga fuentes desde un archivo, y el generador de PNG del camino A está escrito en Python puro: usar Oxygen exigiría Pillow (una dependencia nueva) o instalar la fuente en el sistema.
- Propuesta sin dependencias: un estilo "linear" propio con su paleta, títulos alineados a la izquierda con subtítulo del tipo "Bubble Bobble / 1986 / Taito", líneas blancas finas, la barra negra de ayuda abajo, la fila destacada marcada con una barra blanca a la izquierda y un panel lateral con récord, titular y fecha. La tipografía seguiría siendo pixel propia, más fina; o, si se acepta Pillow solo para el generador, Oxygen leída en tiempo de ejecución desde la carpeta del tema, sin copiarla al repositorio.
