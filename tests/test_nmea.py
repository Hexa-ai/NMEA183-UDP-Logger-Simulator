import unittest
from src.nmea_utils import NMEAGenerator

class TestNMEAGenerator(unittest.TestCase):
    def test_checksum(self):
        # Example from NMEA spec or known frames
        # "GP,1" -> 0A
        content = "GP,1"
        calc = NMEAGenerator.calculate_checksum(content)
        self.assertEqual(calc, "0A")

    def test_mwv(self):
        # $IIMWV,017,R,02.91,N,A*2F
        # talker II (Integrated Instrument - let's stick to MWV default logic)
        # NMEAGenerator.mwv(talker_id="II", angle=17, reference="R", speed=2.91, unit="N", status="A")
        # output number formating is .1f => 17.0
        
        frame = NMEAGenerator.mwv(talker_id="WI", angle=10.5, speed=20.0)
        # Check start and end
        self.assertTrue(frame.startswith("$WIMWV,10.5,R,20.0,N,A*"))
        self.assertTrue(frame.endswith("\r\n"))

    def test_formatting(self):
        # Check simple simple case
        # $HEHDT,10.1,T*hh
        frame = NMEAGenerator.hdt(heading=10.123)
        self.assertIn("10.1,T", frame)

if __name__ == '__main__':
    unittest.main()
