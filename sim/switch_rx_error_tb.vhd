library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_rx_error_tb is generic(P:positive:=2;W:positive:=4;FLOOD_ONLY:boolean:=false);end;
architecture tb of switch_rx_error_tb is
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
  constant F0:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"00",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"13",x"B3",x"47",x"1B");
 constant F1:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"01",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"12",x"36",x"9E",x"24");
 constant F2:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"02",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"E0",x"96",x"C3",x"78");
 constant F3:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"03",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"B4",x"BF",x"C4",x"E0");
 constant F4:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"04",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"46",x"92",x"5B",x"C5");
 constant F5:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"05",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"79",x"B3",x"E9",x"09");
 constant F6:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"06",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"96",x"5D",x"44",x"73");
 constant F7:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"07",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"53",x"17",x"E7",x"52");
 constant F8:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"08",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"E3",x"30",x"7A",x"71");
 constant F9:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"09",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"45",x"94",x"0C",x"6D");
 constant F10:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"0A",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"5A",x"2C",x"8B",x"B4");
 constant F11:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"0B",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"9A",x"0C",x"BA",x"41");
 constant F12:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"0C",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"22",x"54",x"3F",x"A2");
 constant F13:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"0D",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"87",x"49",x"1D",x"E3");
 constant F14:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"0E",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"2B",x"82",x"62",x"A9");
 constant F15:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"0F",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"60",x"9D",x"68",x"D5");
 constant F16:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"10",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"60",x"E7",x"D3",x"C4");
 constant F17:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"11",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"FD",x"7B",x"1F",x"9D");
 constant F18:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"12",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"E5",x"B6",x"1D",x"67");
 constant F19:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"13",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"EE",x"49",x"D3",x"62");
 constant F20:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"14",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"CD",x"7C",x"11",x"F4");
 constant F21:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"15",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"B3",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"FD",x"8A",x"07",x"7C");
 constant F22:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"16",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"BA",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"F4",x"7F",x"4A",x"32");
 constant F23:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"17",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"C1",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"EE",x"E2",x"07",x"5B");
 constant F24:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"18",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"C8",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"69",x"BE",x"16",x"4C");
 constant F25:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"19",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"D7",x"BE",x"42",x"29");
 constant F26:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"1A",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"D6",x"E7",x"F8",x"09",x"1A",x"2B",x"3C",x"4D",x"5E",x"6F",x"80",x"91",x"A2",x"99",x"62",x"26",x"CC");
 constant F27:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"1B",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"11",x"22",x"33",x"44",x"55",x"66",x"77",x"88",x"99",x"AA",x"BB",x"CC",x"DD",x"EE",x"FF",x"10",x"21",x"32",x"43",x"54",x"65",x"76",x"87",x"98",x"A9",x"E5",x"51",x"1D",x"6F");
 constant F28:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"1C",x"C4",x"D5",x"E6",x"F7",x"08",x"19",x"2A",x"3B",x"4C",x"5D",x"6E",x"7F",x"90",x"A1",x"B2",x"C3",x"D4",x"E5",x"F6",x"07",x"18",x"29",x"3A",x"4B",x"5C",x"6D",x"7E",x"8F",x"A0",x"B1",x"C2",x"D3",x"E4",x"F5",x"06",x"17",x"28",x"39",x"4A",x"5B",x"6C",x"7D",x"8E",x"9F",x"B0",x"AC",x"9A",x"8F",x"89");
 constant F29:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"1D",x"CB",x"DC",x"ED",x"FE",x"0F",x"20",x"31",x"42",x"53",x"64",x"75",x"86",x"97",x"A8",x"B9",x"CA",x"DB",x"EC",x"FD",x"0E",x"1F",x"30",x"41",x"52",x"63",x"74",x"85",x"96",x"A7",x"B8",x"C9",x"DA",x"EB",x"FC",x"0D",x"1E",x"2F",x"40",x"51",x"62",x"73",x"84",x"95",x"A6",x"B7",x"1E",x"20",x"B1",x"E6");
 constant F30:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"80",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"1E",x"D2",x"E3",x"F4",x"05",x"16",x"27",x"38",x"49",x"5A",x"6B",x"7C",x"8D",x"9E",x"AF",x"C0",x"D1",x"E2",x"F3",x"04",x"15",x"26",x"37",x"48",x"59",x"6A",x"7B",x"8C",x"9D",x"AE",x"BF",x"D0",x"E1",x"F2",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"27",x"9E",x"1F",x"22");
 constant F31:bytes_t(0 to 63):=(x"FF",x"FF",x"FF",x"FF",x"FF",x"FF",x"02",x"00",x"00",x"00",x"00",x"80",x"88",x"B5",x"1F",x"D9",x"EA",x"FB",x"0C",x"1D",x"2E",x"3F",x"50",x"61",x"72",x"83",x"94",x"A5",x"B6",x"C7",x"D8",x"E9",x"FA",x"0B",x"1C",x"2D",x"3E",x"4F",x"60",x"71",x"82",x"93",x"A4",x"B5",x"C6",x"D7",x"E8",x"F9",x"0A",x"1B",x"2C",x"3D",x"4E",x"5F",x"70",x"81",x"92",x"A3",x"B4",x"C5",x"C3",x"52",x"65",x"D1");
 function byte_at(id,idx:integer) return std_logic_vector is begin case id is
  when 0=>return F0(idx);
 when 1=>return F1(idx);
 when 2=>return F2(idx);
 when 3=>return F3(idx);
 when 4=>return F4(idx);
 when 5=>return F5(idx);
 when 6=>return F6(idx);
 when 7=>return F7(idx);
 when 8=>return F8(idx);
 when 9=>return F9(idx);
 when 10=>return F10(idx);
 when 11=>return F11(idx);
 when 12=>return F12(idx);
 when 13=>return F13(idx);
 when 14=>return F14(idx);
 when 15=>return F15(idx);
 when 16=>return F16(idx);
 when 17=>return F17(idx);
 when 18=>return F18(idx);
 when 19=>return F19(idx);
 when 20=>return F20(idx);
 when 21=>return F21(idx);
 when 22=>return F22(idx);
 when 23=>return F23(idx);
 when 24=>return F24(idx);
 when 25=>return F25(idx);
 when 26=>return F26(idx);
 when 27=>return F27(idx);
 when 28=>return F28(idx);
 when 29=>return F29(idx);
 when 30=>return F30(idx);
 when 31=>return F31(idx);
 when others=>assert false report "Unknown test frame" severity failure;return x"00";end case;end;
 type counts_t is array(natural range<>) of natural;
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal rclk,tclk:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal enabled:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv,re,tv:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal counts:counts_t(0 to P-1):=(others=>0);signal cc:natural:=0;
 signal expected_frame:natural:=0;signal expected_ingress:natural:=0;
 signal cd:std_logic_vector(7 downto 0);signal cv,cl:std_logic;
 signal unused_ready,unused_ack,unused_err:std_logic;signal unused_data:std_logic_vector(31 downto 0);
 type errors_t is array(natural range<>) of integer;
 constant ERROR_POSITIONS:errors_t:=(0,7,8,40,67,68,71,72);
begin
 clk<=not clk after 4 ns;
 clocks:for i in 0 to P-1 generate
  rclk(i)<=not rclk(i) after 4 ns+i*400 fs;
  tclk(i)<=not tclk(i) after 4 ns+(i+1)*800 fs;
 end generate;
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY)
 port map(clk=>clk,rst=>rst,rx_clk=>rclk,tx_clk=>tclk,rx_enabled=>enabled,tx_enabled=>enabled,
 rx_data=>rxd,rx_valid=>rv,rx_error=>re,tx_data=>txd,tx_valid=>tv,tx_ready=>(others=>'1'),
 cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>unused_ready,
 cpu_tx_data=>cd,cpu_tx_valid=>cv,cpu_tx_last=>cl,cpu_tx_ready=>'1',
 wb_cyc=>'0',wb_stb=>'0',wb_we=>'0',wb_adr=>(others=>'0'),wb_dat_w=>(others=>'0'),wb_sel=>"1111",
 wb_dat_r=>unused_data,wb_ack=>unused_ack,wb_err=>unused_err);
 physical:for portnum in 0 to P-1 generate
 process(tclk(portnum)) variable idx:natural:=0;variable value:std_logic_vector(7 downto 0);
 begin if rising_edge(tclk(portnum)) then
 if rst='1' then counts(portnum)<=0;idx:=0;
 elsif tv(portnum)='1' then
 assert portnum/=expected_ingress report "Frame returned to ingress" severity failure;
 assert idx<72 report "Physical frame too long" severity failure;
 if idx<7 then value:=x"55";elsif idx=7 then value:=x"D5";else value:=byte_at(expected_frame,idx-8);end if;
 assert txd(8*portnum+7 downto 8*portnum)=value report "RX_ER frame escaped or recovery frame corrupted" severity failure;
 idx:=idx+1;
 elsif idx>0 then assert idx=72 report "Truncated recovery frame" severity failure;
 counts(portnum)<=counts(portnum)+1;idx:=0;
 end if;end if;end process;
 end generate;
 process(clk) variable idx:natural:=0;
 begin if rising_edge(clk) then
 if rst='1' then cc<=0;idx:=0;
 elsif cv='1' then
 assert idx<60 severity failure;
 assert cd=byte_at(expected_frame,idx) report "RX_ER frame escaped to CPU or recovery corrupted" severity failure;
 if cl='1' then assert idx=59 severity failure;cc<=cc+1;idx:=0;else idx:=idx+1;end if;
 end if;end if;end process;
 stimulus:process
 procedure tick(portnum:natural) is begin
 if portnum=0 then wait until rising_edge(rclk(0));else wait until rising_edge(rclk(1));end if;wait for 1 ps;end;
 procedure fall(portnum:natural) is begin
 if portnum=0 then wait until falling_edge(rclk(0));else wait until falling_edge(rclk(1));end if;end;
 procedure inject(portnum,id:natural;error_at:integer:=-1;limit:natural:=72) is
 begin
 fall(portnum);
 for b in 0 to limit-1 loop
 rv(portnum)<='1';if b<7 then rxd(8*portnum+7 downto 8*portnum)<=x"55";
 elsif b=7 then rxd(8*portnum+7 downto 8*portnum)<=x"D5";
 else rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b-8);end if;
 if b=error_at then re(portnum)<='1';else re(portnum)<='0';end if;
 tick(portnum);fall(portnum);
 end loop;
 if limit<72 then return;end if; -- Leave DV asserted for reset-during-frame case.
 rv(portnum)<='0';if error_at=72 then re(portnum)<='1';else re(portnum)<='0';end if;
 for b in 0 to 11 loop tick(portnum);re(portnum)<='0';end loop;
 end;
 procedure expect_delivery(id,portnum:natural;variable wanted:inout counts_t;variable cwant:inout natural) is
 variable done:boolean;
 begin
 for i in 0 to P-1 loop if i/=portnum then wanted(i):=wanted(i)+1;end if;end loop;cwant:=cwant+1;
 for b in 0 to 699 loop
 wait until rising_edge(clk);wait for 1 ns;done:=cc=cwant;
 for i in 0 to P-1 loop done:=done and counts(i)=wanted(i);end loop;
 exit when done;
 end loop;
 assert done report "Good recovery or unknown-destination/FDB-isolation delivery missing" severity failure;
 wait for 600 ns;
 assert cc=cwant report "CPU received extra errored frame" severity failure;
 for i in 0 to P-1 loop assert counts(i)=wanted(i) report "Extra physical errored frame" severity failure;end loop;
 end;
 variable wanted:counts_t(0 to P-1):=(others=>0);variable cwant:natural:=0;
 variable bad,good,probe:natural;
 begin
 wait for 160 ns;rst<='0';wait for 2 us;
 expected_frame<=0;inject(0,0);expect_delivery(0,0,wanted,cwant);
 for k in ERROR_POSITIONS'range loop
 bad:=3*k+1;good:=bad+1;probe:=bad+2;
 expected_frame<=good;expected_ingress<=0;
 inject(0,bad,ERROR_POSITIONS(k));inject(0,good);
 expect_delivery(good,0,wanted,cwant);
 -- A rejected source must not be learned. Unknown destination must still reach CPU.
 expected_frame<=probe;expected_ingress<=1;inject(1,probe);
 expect_delivery(probe,1,wanted,cwant);
 report "PASS PHY error at wire byte="&integer'image(ERROR_POSITIONS(k))&"; good minimum-IFG recovery and rejected source not learned";
 end loop;
 -- An idle error is not attributed to a future frame.
 expected_frame<=26;expected_ingress<=0;
 wait until falling_edge(rclk(0));re(0)<='1';tick(0);re(0)<='0';
 inject(0,26);expect_delivery(26,0,wanted,cwant);
 -- Reset in an errored incomplete packet must not retain an abort on restart.
 inject(0,28,20,28);rst<='1';wait for 160 ns;rv<=(others=>'0');re<=(others=>'0');
 wanted:=(others=>0);cwant:=0;rst<='0';wait for 2 us;
 expected_frame<=29;expected_ingress<=0;inject(0,29);expect_delivery(29,0,wanted,cwant);
 report "All tests completed.";wait;
 end process;
end;
