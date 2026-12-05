# Cobertura sobre la colección de FBNeo de la iMac

Medición del 2026-11-25, repetida el 2026-11-26 después de ampliar el intérprete. Se cruzaron tres fuentes:

- la lista de ROMs de la iMac: 586 juegos, todos de FinalBurn Neo (fbneo, neogeo, cps1/2/3 y toaplan_cave_stg);
- el `hiscore.dat` que usa FBNeo en la iMac, que define qué juegos guardan récords en un `.hi`;
- las definiciones de hi2txt-xml, revisión `990fca26edb8cd9e37ab0b569d5d59b06e31f0e0`, con el intérprete del proyecto.

La lista de ROMs, el `hiscore.dat` y los `.hi` quedan fuera del repositorio. Este documento solo recoge cantidades y motivos.

Para repetir la medición con otra colección:

```sh
PYTHONPATH=src python -m arcade_hall_of_fame.hi2txt.conformance local/hi2txt-xml/<revisión> \
    --hiscore-dat <hiscore.dat de FBNeo> --juegos <lista de .zip, uno por línea> [--detalle]
```

## Resultado

| Situación | Juegos |
| --- | --- |
| Total de la colección | 586 |
| **(a) FBNeo guarda récords** (tienen entrada en `hiscore.dat`) | **437** |
| **(b) El intérprete puede leerlos hoy** | **256** (59 % de los que guardan récords; 244 el 2026-11-25) |
| **(c) Guardan récords pero no se pueden leer** | **181** |
| FBNeo no guarda récords en `.hi` (sin entrada en `hiscore.dat`) | 149 |

"Se puede leer" significa que la definición carga sin operaciones pendientes y que su tamaño y sus regiones de memoria coinciden con lo que guarda FBNeo. Galaga, Bubble Bobble, Pac-Man y Out Run están confirmados con un archivo real; para el resto, la confirmación llegará con el primer `.hi` de cada juego.

## Motivos de (c)

| Motivo | Juegos | Qué haría falta |
| --- | --- | --- |
| hi2txt-xml no tiene definición para el juego | 172 | Escribir definiciones nuevas (idealmente, aportarlas a hi2txt-xml) o aceptar que esos juegos no entren al ranking |
| La definición describe otro archivo (`nvram`, `saveram`, `eeprom`...), no el `.hi` que guarda FBNeo | 5 | Una definición para el `.hi` de FBNeo |
| El tamaño del `.hi` de FBNeo no coincide con la definición | 2 | Revisar si FBNeo guarda más datos que MAME y adaptar la definición |
| Mismo tamaño, pero otras regiones de memoria | 1 | Comparar con una muestra real antes de usarla |
| La definición tiene un error propio | 1 | Corregir la definición |

Ya no queda ningún juego de la colección frenado por operaciones del intérprete. El 2026-11-25 eran 13; el 2026-11-26 se implementaron las seis operaciones que usaban, siguiendo la documentación oficial del formato y comprobándolas con los casos de prueba de hi2txt-xml:

| Operación | Juegos | Ejemplo |
| --- | --- | --- |
| Charset predefinido `CS_NUMBER[desplazamiento,delta]` | 5 (aerofgt, armwar, dimahoo, exedexes, gnbarich) | cifras 0 a 9 desde el código ASCII 0x30, más el desplazamiento; el delta separa cifras consecutivas |
| `format@formatter` (formato estilo Java, de un solo valor) | 3 (goldnaxe, mrdo, outrun) | `%02d`, `%.1f` (redondea la mitad hacia arriba, como Java) |
| `char@src` hexadecimal sin `0x` | 2 (futaribl, solrwarr) | `src="2D"` |
| `base="256"`: un byte por cifra decimal | 1 (galaga88) | `00 02 07 00 06 03` → 27063 |
| Formato implícito `>N`: desplazamiento de N bits a la derecha | 1 (tgm2p) | `>2;%4` |
| `line-ignore` sin `:valor`: omite las filas con esa columna vacía | 1 (tmnt2pj) | `line-ignore="NAME"` |

De esos 13, 12 se leen ahora. tgm2p no: con las operaciones resueltas se ve que su definición describe la `eeprom`, no el `.hi`, y pasa a la fila "otro archivo". En toda la biblioteca de hi2txt-xml quedan 14 juegos (3 definiciones base) con operaciones pendientes, ninguno en esta colección: columnas dentro de `divide` y un `case` con `operator="="`.

El mayor obstáculo son los 172 juegos sin definición, no el intérprete.

Los 149 juegos sin entrada en `hiscore.dat` incluyen muchos de Neo Geo, que guardan sus récords en otro tipo de archivo, o no los guardan. Ver la sección siguiente.

## Récords en la memoria no volátil (`.nv` y `.fs`)

Investigado el 2026-12-05 sobre el código de FBNeo (`src/burner/nvram.cpp`, `src/burn/devices/eeprom.cpp`, `src/burn/hiscore.cpp` y los drivers) y el core libretro (`src/burner/libretro/libretro.cpp`). Además del `.hi`, FBNeo deja en la misma carpeta (`saves/FinalBurn Neo/fbneo/`) la memoria no volátil de la placa, siempre sin cabecera ni compresión:

| Archivo | Qué es | Formato |
| --- | --- | --- |
| `<juego>.nv` | La EEPROM serie (93C46, 93C56...) que emula `eeprom.cpp`. Se escribe al salir del juego aunque el juego no la use (la deja en `FF`). | Volcado tal cual, del tamaño del chip (128 bytes una 93C46). Con palabras de 16 bits, cada palabra va en **big endian**; MAME las guarda en little endian, y por eso las definiciones `eeprom` de 16 bits de hi2txt llevan `byte-swap="2"`, que con el `.nv` sobra. |
| `<juego>.fs` | Todas las áreas que el driver declara como NVRAM (`ACB_NVRAM`), una detrás de otra. Se escribe al salir del juego. Los cores viejos lo guardaban comprimido con la cabecera `FB1 FS1 `; el actual ya no. | Volcado tal cual. Con una sola área coincide con el archivo de MAME (`nvram`, `saveram`, `earom`...), con las palabras de 16 bits en el mismo orden: el `.fs` de un juego de Neo Geo (64 KB) empieza con el mismo `ABKCPUR MAO K` (el "BACKUP RAM OK" del BIOS con los bytes de a pares invertidos) que el `saveram` de MAME de los casos de prueba de hi2txt-xml. |

### Qué lee el escaneo

El escaneo usa el `.hi` salvo que la definición de hi2txt-xml no lo describa y sí describa el `.nv` (estructura `eeprom`) o el `.fs` (cualquier otra: `nvram`, `saveram`, `eeprom` de un driver que la declara como NVRAM...). El tamaño tiene que coincidir exactamente con el de la definición; si no, el juego queda en `pendientes` con el motivo "el archivo no coincide con la definición". Un `.nv` o `.fs` que ninguna definición describe se ignora sin anotarlo, porque casi siempre guarda solo ajustes y contadores. La herramienta de prueba también los acepta: `python -m arcade_hall_of_fame.hi2txt mslug copia/mslug.fs`.

### Cuántos juegos de la colección

De los 586 juegos, **49** tienen una definición que describe la memoria no volátil y ninguna que sirva para el `.hi` de FBNeo (porque no tienen entrada en `hiscore.dat` o porque su definición describe solo la nvram). Ahora se pueden leer en cuanto aparezca su archivo, si el tamaño coincide:

| Grupo | Juegos | Tamaño |
| --- | --- | --- |
| Neo Geo (`saveram`, 64 KB) | 20: alpham2, androdun, blazstar, crswd2bl, eightman, gpilots, kof94, kof95, kof96, kof98, kof99, kof2000, kof2002, mslug, mslug3, mslug4, mslug5, pbobblen, preisle2, turfmast | Coincide: el driver declara solo los 64 KB de la SRAM (en modo MVS; en modo AES no hay `.fs`). `mslug` se probó con el `saveram` de los casos de prueba renombrado a `.fs`. |
| Williams (`nvram`, 1 KB) | 3: bubbles, robotron, sinistar | Coincide en tamaño (el driver declara 0x400 bytes); falta confirmar el contenido con un archivo real. |
| CAVE CV1000 (`eeprom`, 512 bytes) | 4: ibara, ibarablk, mmpork, pinkswts | Va en el `.fs`: el driver guarda la EEPROM del RTC9701 como NVRAM, en el mismo orden que MAME. |
| Psikyo (`eeprom`, 256 bytes, 8 bits) | 1: tgm2p | Va en el `.nv` (93C56 de 8 bits, sin problema de orden). |
| Otros (`nvram`, `eeprom`, `x2212`, `game`) | 21: cyvern, ddpsdoj, journey, kick, klax, krull, mk, mk2, mwalk, narc, qbert, qix, rampage, shollow, smashtv, spyhunt, starwars, tapper, trackfld, tron, zookeep | Sin confirmar: depende de qué áreas declare cada driver. ddpsdoj describe la memoria flash (`game`), que FBNeo guarda en otro archivo, así que no se va a poder leer. |

Otros 34 juegos tienen definiciones para las dos cosas y entrada en `hiscore.dat`; esos se siguen leyendo desde el `.hi`.

### Los archivos de la iMac (2026-12-05)

Se copiaron a una carpeta fuera del repositorio y se probaron con el intérprete y con un escaneo a una base de prueba: se leen los 6 `.hi` y ninguno de estos:

- **`atetris.fs`** (512 bytes): la NVRAM de la placa (0x2400-0x25FF). hi2txt-xml no tiene ninguna definición de Atari Tetris. En 0x1E0 hay una tabla de 3 puestos de 10 bytes con la puntuación en BCD (10000, 9000 y 8000, con las mismas iniciales codificadas: parece la de fábrica); el resto son contadores y ajustes duplicados. La partida de Nico del 5/12 no pidió iniciales, así que no entró en esa tabla. Queda como posible definición propia a futuro.
- **`ddonpach.nv`** (128 bytes): la EEPROM 93C46 de DoDonPachi, con los ajustes de la placa (`00 0C FF FB`...). La definición de hi2txt describe solo el `.hi`: el juego no guarda los récords en la EEPROM, sino en RAM.
- **`dkong.nv`** (128 bytes, todo `FF`): el driver de Donkey Kong inicia la EEPROM de los hacks de Braze (`dkongx` y otros) para todos los sets, y al salir la escribe aunque Donkey Kong no la use. No tiene datos.
- `outrun.fs` (64 KB), `nbajamte.fs` (16 KB) y `goalx3.fs` (64 KB): NVRAM de ajustes; sin definición que los describa (outrun se lee desde su `.hi`).

### Por qué no hay `atetris.hi`, `dkong.hi` ni `ddonpach.hi`

Los tres tienen entrada en el `hiscore.dat` de FBNeo y sus drivers tienen `BDF_HISCORE_SUPPORTED`; tener NVRAM o EEPROM no desactiva el `.hi`. El `.hi` se escribe al salir (`HiscoreExit`) solo si `HiscoreOkToWrite()` lo permite: si ya había un `.hi`, cuando se confirmó que la tabla se cargó; si es la primera vez, cuando en algún cuadro **todas** las regiones del `hiscore.dat` tuvieron a la vez su byte inicial y final esperados. Si eso no pasa nunca durante la partida, FBNeo no escribe nada y no avisa.

- **dkong** tiene 8 regiones, seis de ellas cifras del "HIGH SCORE 007650" en la memoria de video, que solo coinciden mientras esa cifra está en pantalla. Una sesión corta (el 27/11 se abrieron varios juegos seguidos, pacman a las 12:03 y dkong a las 12:07) alcanza para que no se escriba.
- **ddonpach** (27/11, 10:51) tiene dos regiones en RAM; la explicación probable es la misma.
- **atetris** es el caso raro: tiene una sola región (0x99D, 0x6C bytes, 0x30 al principio y 0x52 al final) y hubo una partida completa. El `hiscore.dat` conserva comentada una entrada anterior (`0x979`, 0x90 bytes) que termina en la misma dirección, lo que sugiere que la entrada no coincide con la RAM del set `atetris` en FBNeo. No se pudo comprobar sin ejecutar el emulador con registro de depuración.

Para confirmarlo hay que jugar cada uno un par de minutos, salir con el menú de RetroArch y ver si aparece el `.hi`.

## Out Run (muestra real, 2026-11-26)

`outrun.hi` (280 bytes) se copió de la iMac sin modificarla. Guarda 20 puestos con puntuación, iniciales, tiempo y ruta; la definición oculta los puestos sin iniciales. El archivo tiene **solo la tabla de fábrica**: siete puestos con iniciales (5.000.000 YU., 4.800.000 BIN, 4.600.000 KAG, 4.400.000 MIY, 4.200.000 MAT, 4.000.000 IKA, 3.800.000 A.O, todos con tiempo 0'00''00) y trece sin iniciales, de 3.600.000 a 1.000.000. No hay ninguna entrada de una partida: la de Nico no llegó a la tabla (seguramente con menos de 1.000.000, el puesto 20) o FBNeo guardó la tabla sin cambios. El caso de prueba de hi2txt-xml para Out Run, que sí incluye partidas con tiempo, coincide exactamente.

## Pac-Man (nueva muestra real)

`pacman.hi` (11 bytes) usa la definición de `puckman` (alias `sameas`), con las mismas regiones de memoria que el `hiscore.dat` de FBNeo. Resultado: **un único récord, 1400 puntos, sin iniciales**. El juego solo guarda la puntuación máxima. Para el ranking habrá que decidir cómo tratar juegos sin iniciales: no pueden atribuirse a una persona desde el archivo.

## Python en la iMac

La iMac tiene **Python 3.8.2**, el de las herramientas de línea de comandos de Apple. Las pruebas se ejecutaron desde una copia temporal en `/tmp`, borrada al terminar, sin instalar nada:

- las 52 pruebas pasan (2 opcionales salteadas);
- las pruebas con muestras reales, leyendo los `galaga.hi` y `bublbobl.hi` originales en modo lectura, pasan y confirman que hash y fecha de modificación no cambian;
- `pacman.hi` da la misma tabla que en Windows.

Para esto hubo que cambiar un alias de tipo, que usaba una sintaxis exclusiva de Python 3.9 o posterior. El objetivo sigue siendo Python 3.11: 3.8 ya no recibe actualizaciones de seguridad, y `pyproject.toml` declara 3.11. Que funcione con el Python del sistema sirve para diagnosticar sin instalar nada.

## Récords que todavía no se pueden leer

Cuando el escaneo encuentra el `.hi` de un juego que no se puede leer (sin definición, con operaciones no soportadas, de otro tamaño o con otras regiones de memoria, o sin entrada en `hiscore.dat`), ya no lo ignora: lo anota en la base con el motivo, la fecha en que apareció y la última modificación del archivo. No se inventa nada: solo se sabe que alguien jugó y que FBNeo guardó una tabla.

```sh
python -m arcade_hall_of_fame pendientes             # lista; destaca NUEVO y CAMBIÓ desde la consulta anterior
python -m arcade_hall_of_fame pendientes --sin-marcar # igual, sin darlos por vistos
```

`NUEVO` es un juego que apareció desde la última consulta; `CAMBIÓ`, uno cuyo archivo se modificó desde entonces (probablemente otra partida). El comando `protector` deja la misma lista en `hof-pendientes.txt`, junto a los PNG, para verla sin abrir la base; solo lo reescribe si cambió. Cuando un juego pasa a leerse (por ejemplo, porque se agregó su definición), sale de la lista en el siguiente escaneo.

## Agregar un juego nuevo

Hace falta, del juego en cuestión:

1. **Una partida con iniciales y la foto de la tabla.** Jugar hasta entrar en la tabla, poner iniciales reconocibles (por ejemplo `ABC`) y sacar una foto de la pantalla de récords completa, con todas las posiciones. La foto es la verdad contra la que se comprueba la definición: posiciones, puntuaciones e iniciales. Mejor dos partidas con resultados distintos, para distinguir qué bytes cambian.
2. **El `.hi` que guardó FBNeo**, copiado (nunca movido ni editado) de la carpeta de partidas, por ejemplo `saves/FinalBurn Neo/fbneo/<juego>.hi`, después de salir del juego, que es cuando FBNeo lo escribe.
3. **La entrada del juego en el `hiscore.dat` de FBNeo**, que dice qué regiones de memoria se guardaron y en qué orden: cada línea `@:maincpu,program,<dirección>,<largo>,<inicio>,<fin>` es un bloque del `.hi`, uno detrás del otro. La suma de los largos es el tamaño del archivo.

Con eso se escribe la definición en el formato de hi2txt ([referencia del XML](https://greatstoneex.github.io/hi2txt-doc/doc/xml.html)): una `<structure file=".hi">` con el tamaño (`<check><size>`) y las regiones (`<check><definition>`), los elementos en orden (`<elt>` o `<loop>` para puntuaciones, iniciales y separadores) y una `<output>` con la tabla. Conviene partir de la definición de un juego del mismo fabricante y la misma época, que suele usar la misma codificación de puntuaciones (BCD o binario) y el mismo juego de caracteres, y confirmarlo byte a byte contra la foto. Se prueba con:

```sh
PYTHONPATH=src python -m arcade_hall_of_fame.hi2txt <juego> ruta/a/una/copia/<juego>.hi
```

y se agrega una prueba con el `.hi` como muestra real local (ver [VALIDACION.md](VALIDACION.md)). Las definiciones de hi2txt-xml no se versionan en este repositorio; la definición nueva queda local, junto a las descargadas, y conviene **proponerla también a [hi2txt-xml](https://github.com/GreatStoneEx/hi2txt-xml)** (un pull request con el XML nuevo, en `src/main/db/`, o un issue con el XML adjunto), que acepta contribuciones de definiciones y es GPL v2. Así le sirve a todos y vuelve en la próxima revisión fijada.

### Primer candidato: Sunset Riders

`ssriders` y sus versiones (`ssridersubc` incluida) tienen entrada en el `hiscore.dat` de FBNeo, así que FBNeo guarda su `.hi`, pero hi2txt-xml no tiene definición para ninguna. La entrada de FBNeo guarda dos bloques: `104400` (0x50 bytes) y `104120` (4 bytes), es decir un `.hi` de 84 bytes. Probablemente el primero sea la tabla y el segundo el máximo que se muestra en pantalla, pero eso hay que confirmarlo con la partida, la foto y el `.hi`. Un punto de partida razonable es la definición de `tmnt2` (Konami, 1991, hardware parecido), con puntuaciones en BCD y su propio juego de caracteres; no hay que suponer que coincide. Una vez escrita, la misma definición, con `<sameas>`, sirve para los demás sets de `ssriders` del mismo bloque de `hiscore.dat`.
