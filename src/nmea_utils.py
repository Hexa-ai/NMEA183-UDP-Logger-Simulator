import operator
from functools import reduce

class NMEAGenerator:
    @staticmethod
    def calculate_checksum(sentence_content):
        """Calculates the NMEA checksum (XOR of all bytes between $ and *)."""
        checksum = reduce(operator.xor, (ord(c) for c in sentence_content), 0)
        return f"{checksum:02X}"

    @staticmethod
    def format_sentence(talker_id, sentence_type, *args):
        """Formats a complete NMEA sentence with checksum."""
        content = f"{talker_id}{sentence_type}," + ",".join(map(str, args))
        checksum = NMEAGenerator.calculate_checksum(content)
        return f"${content}*{checksum}\r\n"

    @staticmethod
    def mwv(talker_id="WI", angle=0.0, reference="R", speed=0.0, unit="N", status="A"):
        """
        Wind Speed and Angle
        $--MWV,x.x,a,x.x,a,A*hh
        Angle: 0-359
        Reference: R = Relative, T = True
        Speed: 0-999.9
        Unit: K = km/h, M = m/s, N = knots
        Status: A = Valid, V = Invalid
        """
        return NMEAGenerator.format_sentence(talker_id, "MWV", f"{angle:.1f}", reference, f"{speed:.1f}", unit, status)

    @staticmethod
    def vbw(talker_id="GP", long_water=0.0, trans_water=0.0, status_water="A",
            long_ground=0.0, trans_ground=0.0, status_ground="A"):
        """
        Dual Ground/Water Speed
        $--VBW,x.x,x.x,A,x.x,x.x,A,x.x,A,x.x,A*hh
        Currently implementing simple version:
        long_water, trans_water, status_water, long_ground, trans_ground, status_ground
        """
        # Note: Some VBW versions have stern speeds too. basic implementation:
        return NMEAGenerator.format_sentence(talker_id, "VBW", 
                                             f"{long_water:.2f}", f"{trans_water:.2f}", status_water,
                                             f"{long_ground:.2f}", f"{trans_ground:.2f}", status_ground)

    @staticmethod
    def dpt(talker_id="SD", depth=0.0, offset=0.0):
        """
        Depth
        $--DPT,x.x,x.x,x.x*hh
        Depth relative to transducer, Offset form transducer (+ = to water line, - = to keel)
        """
        return NMEAGenerator.format_sentence(talker_id, "DPT", f"{depth:.1f}", f"{offset:.1f}")
        
    @staticmethod
    def dbt(talker_id="SD", depth_meters=0.0):
        """
        Depth Below Transducer
        $--DBT,x.x,f,x.x,M,x.x,F*hh
        """
        feet = depth_meters * 3.28084
        fathoms = depth_meters * 0.546807
        return NMEAGenerator.format_sentence(talker_id, "DBT", 
                                             f"{feet:.1f}", "f", 
                                             f"{depth_meters:.1f}", "M", 
                                             f"{fathoms:.1f}", "F")

    @staticmethod
    def hdt(talker_id="HE", heading=0.0):
        """
        Heading, True
        $--HDT,x.x,T*hh
        """
        return NMEAGenerator.format_sentence(talker_id, "HDT", f"{heading:.1f}", "T")

    @staticmethod
    def ths(talker_id="HE", heading=0.0, status="A"):
        """
        True Heading and Status
        $--THS,x.x,a*hh
        Status: A = autonomous, E = estimated, M = manual, S = simulator, V = valid
        """
        return NMEAGenerator.format_sentence(talker_id, "THS", f"{heading:.1f}", status)

    @staticmethod
    def vtg(talker_id="GP", course_true=0.0, course_mag=0.0, speed_knots=0.0, speed_kmh=0.0, mode="A"):
        """
        Course Over Ground and Ground Speed
        $--VTG,x.x,T,x.x,M,x.x,N,x.x,K,a*hh
        """
        return NMEAGenerator.format_sentence(talker_id, "VTG", 
                                             f"{course_true:.1f}", "T", 
                                             f"{course_mag:.1f}", "M", 
                                             f"{speed_knots:.1f}", "N", 
                                             f"{speed_kmh:.1f}", "K", 
                                             mode)

    @staticmethod
    def gll(talker_id="GP", lat=0.0, lat_dir="N", lon=0.0, lon_dir="E", utc_time="000000.00", status="A", mode="A"):
        """
        Geographic Position - Latitude/Longitude
        $--GLL,llll.ll,a,yyyy.yy,a,hhmmss.ss,A,a*hh
        Lat/Lon format is DDMM.MM
        """
        return NMEAGenerator.format_sentence(talker_id, "GLL", 
                                             f"{lat:.4f}", lat_dir, 
                                             f"{lon:.4f}", lon_dir, 
                                             utc_time, status, mode)

    @staticmethod
    def zda(talker_id="GP", utc_time="000000.00", day=1, month=1, year=2000, tz_h=0, tz_m=0):
        """
        Time and Date
        $--ZDA,hhmmss.ss,xx,xx,xxxx,xx,xx*hh
        """
        return NMEAGenerator.format_sentence(talker_id, "ZDA", 
                                             utc_time, 
                                             f"{int(day):02d}", f"{int(month):02d}", f"{int(year):04d}", 
                                             f"{int(tz_h):02d}", f"{int(tz_m):02d}")
