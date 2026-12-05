"""Récords en la memoria no volátil que guarda FBNeo (.nv y .fs), con datos sintéticos."""

import unittest

from arcade_hall_of_fame.hi2txt import decode, parse_definition
from arcade_hall_of_fame.hi2txt.decoder import describes_file
from arcade_hall_of_fame.models import IncompatibleFile
from arcade_hall_of_fame.scanner import REASON_INCOMPATIBLE

from .synthetic import DEMO_BCD, xml
from .test_historial import HistoryTestCase, demo_file

# EEPROM de 16 bits como la describe hi2txt para MAME: MAME guarda las palabras
# en little endian y la definición las da vuelta con byte-swap="2".
DEMO_EEPROM = xml("""
  <structure file="eeprom" byte-swap="2">
    <check><size>8</size></check>
    <loop count="2">
      <elt size="2" type="int" id="SCORE" base="16"/>
      <elt size="2" type="text" id="NAME"/>
    </loop>
  </structure>
  <output><table><column id="RANK" src="index" format="+1"/><column id="SCORE"/><column id="NAME"/></table></output>
""")

# Dos filas: 1234 "AB" y 100 "CD" (base="16": cifras hexadecimales), en el orden de la placa (big endian),
# que es como FBNeo escribe el .nv.
EEPROM_BE = bytes([0x12, 0x34, 0x41, 0x42, 0x01, 0x00, 0x43, 0x44])
EEPROM_MAME = bytes([0x34, 0x12, 0x42, 0x41, 0x00, 0x01, 0x44, 0x43])

# Una definición con .hi y con nvram, como las de varios juegos de hi2txt-xml.
DEMO_NVRAM = xml("""
  <structure file=".hi"><check><size>2</size></check>
    <elt size="2" type="int" id="SCORE" base="16"/></structure>
  <structure file="nvram"><check><size>4</size></check>
    <elt size="2" type="raw" id="AJUSTES"/>
    <elt size="2" type="int" id="SCORE" base="16"/></structure>
  <output><table><column id="RANK" src="index" format="+1"/><column id="SCORE"/></table></output>
""")

SOLO_NVRAM = xml("""
  <structure file="nvram"><check><size>4</size></check>
    <elt size="2" type="raw" id="AJUSTES"/>
    <elt size="2" type="int" id="SCORE" base="16"/></structure>
  <output><table><column id="RANK" src="index" format="+1"/><column id="SCORE"/></table></output>
""")


class DecodeTest(unittest.TestCase):
    def test_eeprom_nv_de_fbneo_va_sin_byte_swap(self):
        definition = parse_definition("demoeep", DEMO_EEPROM)
        esperado = ((1, 1234, "AB"), (2, 100, "CD"))
        self.assertEqual(decode(definition, EEPROM_BE, file_name="demoeep.nv").main_table().rows, esperado)
        # El mismo contenido guardado por MAME sí necesita el byte-swap de la definición.
        self.assertEqual(decode(definition, EEPROM_MAME, file_name="eeprom").main_table().rows, esperado)

    def test_fs_usa_la_estructura_de_nvram_y_hi_la_suya(self):
        definition = parse_definition("demonv", DEMO_NVRAM)
        self.assertEqual(decode(definition, b"\xff\xff\x01\x00", file_name="demonv.fs").main_table().rows,
                         ((1, 100),))
        self.assertEqual(decode(definition, b"\x02\x00", file_name="demonv.hi").main_table().rows, ((1, 200),))

    def test_que_archivo_describe_cada_definicion(self):
        nvram = parse_definition("demonv", DEMO_NVRAM)
        eeprom = parse_definition("demoeep", DEMO_EEPROM)
        solo_hi = parse_definition("demo", DEMO_BCD)
        self.assertTrue(describes_file(nvram, "demonv.fs"))
        self.assertFalse(describes_file(nvram, "demonv.nv"))  # el .nv es solo la EEPROM serie
        self.assertTrue(describes_file(eeprom, "demoeep.nv"))
        self.assertTrue(describes_file(eeprom, "demoeep.fs"))  # EEPROM que el driver declara como NVRAM
        self.assertFalse(describes_file(solo_hi, "demo.fs"))
        self.assertFalse(describes_file(solo_hi, "demo.nv"))
        with self.assertRaises(IncompatibleFile):
            decode(solo_hi, b"\xff" * 18, file_name="demo.fs")

    def test_tamano_distinto_no_se_lee(self):
        with self.assertRaisesRegex(IncompatibleFile, "no coincide"):
            decode(parse_definition("demonv", DEMO_NVRAM), b"\x00" * 6, file_name="demonv.fs")


class ScanNvramTest(HistoryTestCase):
    def setUp(self):
        super().setUp()
        (self.db_dir / "demoeep.xml").write_bytes(DEMO_EEPROM)
        (self.db_dir / "demonv.xml").write_bytes(DEMO_NVRAM)
        (self.db_dir / "solonv.xml").write_bytes(SOLO_NVRAM)
        self.library = type(self.library)(self.db_dir)

    def put(self, name: str, data: bytes) -> None:
        (self.saves / name).write_bytes(data)

    def test_lee_nv_y_fs_descritos_e_ignora_los_demas(self):
        self.put("demoeep.nv", EEPROM_BE)
        self.put("solonv.fs", b"\xff\xff\x03\x00")
        self.put("demo.fs", b"\xff" * 512)        # la definición solo describe el .hi
        self.put("demo.nv", b"\xff" * 128)
        self.put("sindef.fs", b"\x00" * 64)       # sin definición: ajustes, no récords
        report = self.scan()
        self.assertEqual(report.files, 2)
        self.assertEqual(sorted(report.new_observations), ["demoeep", "solonv"])
        self.assertEqual(report.unreadable, [])
        self.assertEqual(report.errors, [])
        self.assertEqual(self.db.source("demoeep")["file_name"], "demoeep.nv")
        top = self.db.observation(self.db.source("solonv")["current_observation_id"])
        self.assertEqual(top["top_score_num"], 300)

    def test_el_hi_tiene_prioridad_sobre_el_fs(self):
        self.put("demonv.hi", b"\x02\x00")
        self.put("demonv.fs", b"\xff\xff\x09\x00")
        self.scan()
        self.assertEqual(self.db.source("demonv")["file_name"], "demonv.hi")
        top = self.db.observation(self.db.source("demonv")["current_observation_id"])
        self.assertEqual(top["top_score_num"], 200)

    def test_hi_que_la_definicion_no_describe_cede_al_fs(self):
        self.put("solonv.hi", b"\x07\x00")
        report = self.scan()
        self.assertEqual([g for g, _ in report.unreadable], ["solonv"])
        self.put("solonv.fs", b"\xff\xff\x04\x00")
        report = self.scan()
        self.assertEqual(report.unreadable, [])
        self.assertEqual(self.db.source("solonv")["file_name"], "solonv.fs")
        self.assertEqual(self.db.unreadable(), [])

    def test_fs_descrito_con_otro_tamano_queda_sin_leer(self):
        self.put("solonv.fs", b"\x00" * 6)
        report = self.scan()
        self.assertEqual(report.unreadable, [("solonv", REASON_INCOMPATIBLE)])

    def test_hiscore_dat_no_se_exige_para_nv_ni_fs(self):
        self.put("demoeep.nv", EEPROM_BE)
        self.put("demo.hi", demo_file([(900, "XY"), (500, "AA"), (400, "BB")]))
        report = self.scan(regions={})
        self.assertEqual(report.new_observations, ["demoeep"])
        self.assertEqual([g for g, _ in report.unreadable], ["demo"])


if __name__ == "__main__":
    unittest.main()
