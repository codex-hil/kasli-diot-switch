library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity switch_trace_system_tb is generic(P:positive:=2;W:positive:=16;FLOOD_ONLY:boolean:=false;TX_OVERFLOW_DIAGNOSTICS:boolean:=true);end;
architecture tb of switch_trace_system_tb is
 function binary(v:std_logic_vector) return string is variable r:string(1 to v'length);
 begin for i in 0 to v'length-1 loop if v(v'left-i)='1' then r(i+1):='1';elsif v(v'left-i)='0' then r(i+1):='0';else r(i+1):='X';end if;end loop;return r;end;

 signal observed_reset:std_logic_vector(P-1 downto 0):=(others=>'0');
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
 constant F0:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"02",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"2F",x"14",x"B4",x"C1");
 constant F1:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"01",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"6B",x"B6",x"29",x"ED");
 constant F2:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"99",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"C6",x"B0",x"A6",x"21");
 constant F3:bytes_t(0 to 63):=(x"01",x"00",x"5E",x"00",x"00",x"01",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"90",x"5D",x"81",x"0C");
 constant F4:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"47",x"74",x"B7",x"8D");
 constant F5:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"47",x"74",x"B7",x"8C");
 constant F6:bytes_t(0 to 1517):=(x"02",x"00",x"00",x"00",x"00",x"02",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"0A",x"0E",x"BF",x"14");
 constant F7:bytes_t(0 to 63):=(x"01",x"80",x"C2",x"00",x"00",x"01",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"AB",x"92",x"9F",x"74");
 function byte_at(id,idx:integer) return std_logic_vector is begin case id is
 when 0=>return F0(idx);
 when 1=>return F1(idx);
 when 2=>return F2(idx);
 when 3=>return F3(idx);
 when 4=>return F4(idx);
 when 5=>return F5(idx);
 when 6=>return F6(idx);
 when 7=>return F7(idx);
 when others=>return x"00";end case;end;
 function length_of(id:integer) return integer is begin case id is
 when 0=>return 64;
 when 1=>return 64;
 when 2=>return 64;
 when 3=>return 64;
 when 4=>return 64;
 when 5=>return 64;
 when 6=>return 1518;
 when 7=>return 64;
 when others=>return 0;end case;end;
 type integers_t is array(natural range<>) of integer;
 signal output_ready:std_logic:='1';
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal clocks:std_logic_vector(P-1 downto 0);
 signal enabled:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv,re,tv,tr:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal exp_mask:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal exp_id:integer:=0;signal cpu_expected:std_logic:='0';
 signal counts:integers_t(0 to P-1):=(others=>0);signal cpu_count:integer:=0;
 signal cidata:std_logic_vector(7 downto 0):=x"00";
 signal civ,cil,cir:std_logic:='0';
 signal wcy,wst,wwe,wack,werr:std_logic:='0';
 signal wadr:std_logic_vector(17 downto 0):=(others=>'0');
 signal wwd,wrd:std_logic_vector(31 downto 0):=(others=>'0');
 signal cdata:std_logic_vector(7 downto 0);signal cv,clast:std_logic;
begin
 clk<=not clk after 4 ns;clocks<=(others=>clk);tr(0)<='1';tr(1)<=output_ready;
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY,TX_OVERFLOW_DIAGNOSTICS=>TX_OVERFLOW_DIAGNOSTICS,TX_REJECT_DIAGNOSTICS=>true,TX_PROGRESS_DIAGNOSTICS=>true,TRACE_PORT=>1)
 port map(clk=>clk,rst=>rst,rx_clk=>clocks,tx_clk=>clocks,
 rx_enabled=>enabled,tx_enabled=>enabled,rx_data=>rxd,rx_valid=>rv,rx_error=>re,
 tx_data=>txd,tx_valid=>tv,tx_ready=>tr,cpu_rx_data=>cidata,cpu_rx_valid=>civ,
 cpu_rx_last=>cil,cpu_rx_error=>'0',cpu_rx_ready=>cir,cpu_tx_data=>cdata,
 cpu_tx_valid=>cv,cpu_tx_last=>clast,cpu_tx_ready=>'1',
 wb_cyc=>wcy,wb_stb=>wst,wb_we=>wwe,wb_adr=>wadr,wb_dat_w=>wwd,
 wb_sel=>"1111",wb_dat_r=>wrd,wb_ack=>wack,wb_err=>werr,tx_reset_observed=>observed_reset);
 monitor:process(clk)
 variable idx:integers_t(0 to P-1):=(others=>0);variable ci:integer:=0;
 variable expected:std_logic_vector(7 downto 0);
 begin if rising_edge(clk) then
 if rst='1' then counts<=(others=>0);cpu_count<=0;idx:=(others=>0);ci:=0;
 else
 for portnum in 0 to P-1 loop
  if tv(portnum)='1' and tr(portnum)='1' then
   assert exp_mask(portnum)='1' report "Unexpected physical egress" severity failure;
   if idx(portnum)<7 then expected:=x"55";
   elsif idx(portnum)=7 then expected:=x"D5";
   else
    assert idx(portnum)<length_of(exp_id)+8 report "Physical frame too long" severity failure;
    expected:=byte_at(exp_id,idx(portnum)-8);
   end if;
   assert txd(8*portnum+7 downto 8*portnum)=expected report "Physical frame byte mismatch" severity failure;
   idx(portnum):=idx(portnum)+1;
  elsif tv(portnum)='0' and idx(portnum)>0 then
   assert idx(portnum)=length_of(exp_id)+8 report "Physical frame length mismatch" severity failure;
   idx(portnum):=0;counts(portnum)<=counts(portnum)+1;
  end if;
 end loop;
 if cv='1' then
  assert cpu_expected='1' report "Unexpected host egress" severity failure;
  assert ci<length_of(exp_id)-4 report "CPU did not strip FCS" severity failure;
  assert cdata=byte_at(exp_id,ci) report "CPU payload mismatch" severity failure;
  if clast='1' then
   assert ci=length_of(exp_id)-5 report "CPU frame length mismatch" severity failure;
   ci:=0;cpu_count<=cpu_count+1;
  else ci:=ci+1;end if;
 end if;
 end if;end if;end process;
 stimulus:process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure inject(portnum,id:integer) is begin
  for b in 0 to 6 loop rxd(8*portnum+7 downto 8*portnum)<=x"55";rv(portnum)<='1';tick;end loop;
  rxd(8*portnum+7 downto 8*portnum)<=x"D5";tick;
  for b in 0 to length_of(id)-1 loop rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b);tick;end loop;
  rv(portnum)<='0';tick;
 end;
 procedure trial(portnum,id:integer;flood:boolean;drop:boolean:=false) is
 variable before:integers_t(0 to P-1);variable cb:integer;
 variable done:boolean;
 begin
 before:=counts;cb:=cpu_count;exp_id<=id;
 if (flood or FLOOD_ONLY) and not drop then exp_mask<=(others=>'1');exp_mask(portnum)<='0';cpu_expected<='1';
 elsif not drop then exp_mask<=(others=>'0');exp_mask(1-portnum)<='1';cpu_expected<='0';
 else exp_mask<=(others=>'0');cpu_expected<='0';end if;
 tick;inject(portnum,id);
 -- Bound the drain by20us; succeed only after every expected full frame arrived.
 for step in 0 to 2499 loop
  tick;done:=true;
  for i in 0 to P-1 loop
   if exp_mask(i)='1' then done:=done and counts(i)=before(i)+1;
   else done:=done and counts(i)=before(i);end if;
  end loop;
  if cpu_expected='1' then done:=done and cpu_count=cb+1;else done:=done and cpu_count=cb;end if;
  if done and step>32 and not drop then exit;end if;
 end loop;
 assert done report "Missing/dropped expected frame" severity failure;
 report "Directed case completed id="&integer'image(id);
 end;
 procedure from_cpu(id:integer) is
 variable before:integer;
 begin before:=counts(1);exp_id<=id;
 if FLOOD_ONLY then exp_mask<=(others=>'1');else exp_mask<=(others=>'0');exp_mask(1)<='1';end if;
 cpu_expected<='0';tick;
 for b in 0 to length_of(id)-5 loop
  cidata<=byte_at(id,b);civ<='1';
  if b=length_of(id)-5 then cil<='1';else cil<='0';end if;
  -- Sample READY before the active edge; hold VALID/data across stalls.
  loop wait until falling_edge(clk);exit when cir='1';end loop;tick;
 end loop;
 civ<='0';cil<='0';
 for step in 0 to 2499 loop tick;exit when counts(1)=before+1;end loop;
 assert counts(1)=before+1 report "CPU ingress failed" severity failure;
 for i in 0 to 31 loop tick;end loop;
 report "CPU ingress completed";
 end;
 procedure host_destination is
 variable before:integers_t(0 to P-1);variable cb:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=1;exp_mask<=(others=>'0');cpu_expected<='1';tick;
 inject(1,1);
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+1;
  for i in 0 to P-1 loop done:=done and counts(i)=before(i);end loop;
  exit when done and step>32;
 end loop;
 assert done report "Host-directed learned unicast was lost or leaked" severity failure;
 report "Host-directed learned unicast completed";
 end;
 procedure set_mask(value:integer) is
 variable done:boolean:=false;
 begin wadr<=std_logic_vector(to_unsigned(3072,18));wwd<=std_logic_vector(to_unsigned(value,32));
 wwe<='1';wcy<='1';wst<='1';
 for i in 0 to 63 loop tick;if wack='1' then done:=true;exit;end if;end loop;
 assert done and werr='0' report "Port-mask CSR write failed" severity failure;
 wcy<='0';wst<='0';for i in 0 to 31 loop tick;end loop;
 end;
 procedure masked_broadcast is
 variable before:integers_t(0 to P-1);variable cb:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=4;cpu_expected<='1';exp_mask<=(others=>'1');exp_mask(0)<='0';exp_mask(1)<='0';tick;
 inject(0,4);
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+1;
  for i in 0 to P-1 loop
   if i<2 then done:=done and counts(i)=before(i);else done:=done and counts(i)=before(i)+1;end if;
  end loop;exit when done and step>32;
 end loop;
 assert done report "Administrative mask lost or leaked a frame" severity failure;
 report "Administrative egress mask completed";
 end;
 procedure concurrent is
 variable before:integers_t(0 to P-1);variable cb,target:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=4;exp_mask<=(others=>'1');cpu_expected<='1';tick;
 for b in 0 to length_of(4)+7 loop
  for i in 0 to 1 loop
   rv(i)<='1';
   if b<7 then rxd(8*i+7 downto 8*i)<=x"55";
   elsif b=7 then rxd(8*i+7 downto 8*i)<=x"D5";
   else rxd(8*i+7 downto 8*i)<=byte_at(4,b-8);end if;
  end loop;tick;
 end loop;rv<=(others=>'0');tick;
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+2;
  for i in 0 to P-1 loop
   if i<2 then target:=1;else target:=2;end if;
   done:=done and counts(i)=before(i)+target;
  end loop;
  exit when done and step>32;
 end loop;
 assert done report "Concurrent ingress lost or duplicated frames" severity failure;
 report "Concurrent ingress completed";
 end;
 procedure write_reg(dev,reg,value:natural) is variable ok:boolean:=false;
 begin
  wadr<=std_logic_vector(to_unsigned(1024*dev+reg,18));wwd<=std_logic_vector(to_unsigned(value,32));
  wwe<='1';wcy<='1';wst<='1';
  for i in 1 to 64 loop tick;if wack='1' then ok:=true;exit;end if;end loop;
  assert ok and werr='0' report "CSR write failed" severity failure;
  wcy<='0';wst<='0';for i in 1 to 4 loop tick;end loop;
 end;
 procedure read_reg(dev,reg:natural;variable value:out natural) is variable ok:boolean:=false;
 begin
  wadr<=std_logic_vector(to_unsigned(1024*dev+reg,18));wwe<='0';wcy<='1';wst<='1';
  for i in 1 to 64 loop tick;
   assert werr='0' report "CSR read error" severity failure;
   if wack='1' then value:=to_integer(unsigned(wrd));ok:=true;exit;end if;
  end loop;
  assert ok report "CSR read timeout" severity failure;
  wcy<='0';wst<='0';for i in 1 to 4 loop tick;end loop;
 end;
 procedure capture(dev,base:natural) is variable status:natural:=0;
 begin
  write_reg(dev,base,1);
  for i in 1 to 40 loop read_reg(dev,base,status);exit when status=2;end loop;
  assert status=2 report "Snapshot not valid" severity failure;
 end;
 procedure raw_word(reg:natural;variable value:out std_logic_vector(31 downto 0)) is variable ok:boolean:=false;
 begin
  wadr<=std_logic_vector(to_unsigned(8192+32+reg,18));wwe<='0';wcy<='1';wst<='1';
  for i in 1 to 64 loop tick;assert werr='0' severity failure;if wack='1' then value:=wrd;ok:=true;exit;end if;end loop;
  assert ok severity failure;wcy<='0';wst<='0';for i in 1 to 4 loop tick;end loop;
 end;
 procedure trace_read(index:natural;variable row:out std_logic_vector(447 downto 0)) is variable status:natural:=0;
 begin
  write_reg(8,33,index);write_reg(8,32,2);
  for i in 1 to 100 loop read_reg(8,32,status);exit when (status/2) mod 2=1;end loop;
  assert (status/2) mod 2=1 and (status/16) mod 8=0 report "Whole-switch trace row not valid" severity failure;
  for k in 0 to 13 loop raw_word(8+k,row(32*k+31 downto 32*k));end loop;
 end;
 variable expected_error:boolean:=false;
 variable trace_row:std_logic_vector(447 downto 0);variable trace_rows,session_low:natural;
 variable progress_before,blocked_before,max_before,progress_after:natural;
 variable before_count,drops,v,first_low:natural;variable first_high:std_logic_vector(31 downto 0);
 begin
 assert P=2 and not FLOOD_ONLY and TX_OVERFLOW_DIAGNOSTICS severity failure;
 for i in 0 to 15 loop tick;end loop;rst<='0';
 for i in 0 to 255 loop tick;end loop;
 trial(0,0,true);trial(1,1,false); -- learn A and B, drain warmup
 capture(7,32);read_reg(7,34,v);assert v=8 severity failure;
 read_reg(7,38,progress_before);read_reg(7,40,v);assert v=0 report "Unexpected pretrial blocked cycles" severity failure;
 before_count:=counts(1);exp_id<=6;exp_mask<="10";cpu_expected<='0';
 output_ready<='0';tick;
 for i in 1 to 12 loop inject(0,6);for j in 1 to 12 loop tick;end loop;end loop;
 for i in 1 to 1024 loop tick;end loop;
 capture(6,0);read_reg(6,2,v);assert v=15 report "Missing extended physical/CPU TX counters" severity failure;
 read_reg(6,4,v);assert v=0 severity failure;
 read_reg(6,6,drops);assert drops>0 and drops<12 report "No bounded output overflow" severity failure;
 read_reg(6,7,v);assert v=0 severity failure;
 read_reg(6,16,v);assert v=drops report "Data-only cause not equal total overflow" severity failure;
 read_reg(6,18,v);assert v=0 severity failure;read_reg(6,20,v);assert v=0 severity failure;
 read_reg(6,28,v);assert v=0 severity failure;read_reg(6,29,v);assert v=0 severity failure;
 read_reg(6,30,first_low);
 wadr<=std_logic_vector(to_unsigned(6144+31,18));wwe<='0';wcy<='1';wst<='1';
 for i in 1 to 64 loop tick;exit when wack='1';end loop;
 assert wack='1' and werr='0' severity failure;first_high:=wrd;wcy<='0';wst<='0';for i in 1 to 4 loop tick;end loop;
 assert first_high(31)='1' report "TX first fault not valid" severity failure;
 assert first_low/65536>first_low mod 65536 report "First fault pending/free mismatch" severity failure;
 read_reg(6,32,v);assert v=0 severity failure;read_reg(6,33,v);assert v=0 severity failure;
 read_reg(6,8,v);assert v=0 report "CPU overflow attributed incorrectly" severity failure;
 capture(4,0);read_reg(4,4,v);assert v=13 report "Ingress did not accept all test frames" severity failure;
 read_reg(4,12,v);assert v=0 report "Ingress overflow confounds TX accounting" severity failure;
 capture(7,32);read_reg(7,40,blocked_before);read_reg(7,44,max_before);
 assert blocked_before>1518 and max_before>1518 report "No TX monitor backpressure during output stop" severity failure;
 capture(7,0);read_reg(7,8,v);assert v=0 report "TX monitor port isolation failure" severity failure;
 output_ready<='1';
 for i in 1 to 12000 loop tick;end loop;
 assert counts(1)-before_count+drops=12 report "Whole-switch accepted+TX drops != offered" severity failure;
 capture(7,32);read_reg(7,38,progress_after);
 assert progress_after-progress_before=(12-drops)*1526 report "TX progress accepted-byte conservation mismatch" severity failure;
 read_reg(7,40,v);assert v>=blocked_before severity failure;
 read_reg(7,44,v);assert v>=max_before severity failure;
 capture(6,0);read_reg(6,6,v);assert v=drops report "TX counters consumed by read/drain" severity failure;
 before_count:=counts(1);inject(0,6);
 for i in 1 to 2500 loop tick;end loop;
 assert counts(1)=before_count+1 report "No forwarding recovery" severity failure;
 capture(6,0);read_reg(6,6,v);assert v=drops severity failure;
 read_reg(6,30,v);assert v=first_low report "First TX fault changed after drain/recovery" severity failure;
 capture(7,32);read_reg(7,48,v);assert v=0 severity failure;
 read_reg(7,32+4,progress_before);
 observed_reset(1)<='1';for i in 1 to 12 loop tick;end loop;observed_reset(1)<='0';
 capture(7,32);read_reg(7,48,v);assert v=1 report "Observed reset edge missing or history cleared" severity failure;
 read_reg(7,32+4,progress_after);assert progress_after>progress_before severity failure;
 read_reg(7,40,v);assert v>=blocked_before report "Observed reset cleared blocked history" severity failure;
 read_reg(8,36,v);assert v=65536 severity failure;
 write_reg(8,32,1);for i in 1 to 12 loop tick;end loop;read_reg(8,34,session_low);assert session_low=1 severity failure;
 trace_read(0,trace_row);trace_rows:=to_integer(unsigned(trace_row(268 downto 262)));
 assert trace_rows>0 and trace_rows<=64 severity failure;
 for i in 0 to trace_rows-1 loop
  trace_read(i,trace_row);assert unsigned(trace_row(325 downto 320))=i and unsigned(trace_row(423 downto 360))=session_low severity failure;
  report "WB_TRACE_REPLY " & binary(trace_row);
 end loop;
 -- Unselected physical port window must not alias selected port.
 wadr<=std_logic_vector(to_unsigned(8192,18));wwe<='0';wcy<='1';wst<='1';
 for i in 1 to 64 loop tick;if werr='1' then expected_error:=true;exit;end if;end loop;
 assert expected_error and wack='0' report "Unselected trace window aliased" severity failure;
 wcy<='0';wst<='0';for i in 1 to 4 loop tick;end loop;
 -- Global reset is a new boot, invalidating every host bulk identity.
 rst<='1';for i in 1 to 16 loop tick;end loop;rst<='0';for i in 1 to 256 loop tick;end loop;
 read_reg(8,32,v);assert v mod 8=0 report "Trace status survived reset" severity failure;
 read_reg(8,34,v);assert v=0 report "Global reset did not clear management token" severity failure;
 raw_word(8,first_high);assert first_high=x"00000000" report "Old trace payload exposed after reset" severity failure;
 report "PASS selected core trace allrows viaWishbone device8; window isolation and global reset";
 report "Whole-switch offered12, TX overflow=" & integer'image(drops) & ", accepted=" & integer'image(12-drops);
 report "PASS full switch TX progress Wishbone: output stall, physical port isolation, accepted byte conservation and forwarding recovery";
 report "All tests completed.";wait;
 end process;
end;
