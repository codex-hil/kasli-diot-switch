library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity switch_async_tb is generic(P:positive:=2;W:positive:=16;FLOOD_ONLY:boolean:=false);end;
architecture tb of switch_async_tb is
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
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal clocks:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal rx_clocks:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal rx_run:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal command,ingress_done,frame_id:integers_t(0 to P-1):=(others=>0);
 signal cut_at:integers_t(0 to P-1):=(others=>100000);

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
 clk<=not clk after 4 ns;port_clocks:for i in 0 to P-1 generate
 process begin wait for 4 ns + ((i mod 3)-1)*400 fs;if rx_run(i)='1' then rx_clocks(i)<=not rx_clocks(i);end if;end process;
 process begin wait for 4 ns + ((i mod 2)*2-1)*800 fs;clocks(i)<=not clocks(i);end process;
 end generate;tr<=(others=>'1');
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY)
 port map(clk=>clk,rst=>rst,rx_clk=>rx_clocks,tx_clk=>clocks,
 rx_enabled=>enabled,tx_enabled=>enabled,rx_data=>rxd,rx_valid=>rv,rx_error=>re,
 tx_data=>txd,tx_valid=>tv,tx_ready=>tr,cpu_rx_data=>cidata,cpu_rx_valid=>civ,
 cpu_rx_last=>cil,cpu_rx_error=>'0',cpu_rx_ready=>cir,cpu_tx_data=>cdata,
 cpu_tx_valid=>cv,cpu_tx_last=>clast,cpu_tx_ready=>'1',
 wb_cyc=>wcy,wb_stb=>wst,wb_we=>wwe,wb_adr=>wadr,wb_dat_w=>wwd,
 wb_sel=>"1111",wb_dat_r=>wrd,wb_ack=>wack,wb_err=>werr);
 ingress_drivers:for portnum in 0 to P-1 generate
 process
 procedure rx_tick is begin wait until rising_edge(rx_clocks(portnum));wait for 1 ns;end;
 variable id,limit:integer;
 begin
 wait until command(portnum)/=ingress_done(portnum);
 id:=frame_id(portnum);limit:=cut_at(portnum);
 for b in 0 to length_of(id)+7 loop
  exit when b=limit;
  rv(portnum)<='1';
  if b<7 then rxd(8*portnum+7 downto 8*portnum)<=x"55";
  elsif b=7 then rxd(8*portnum+7 downto 8*portnum)<=x"D5";
  else rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b-8);end if;
  rx_tick;
 end loop;
 if limit<length_of(id)+8 then
  ingress_done(portnum)<=command(portnum);wait until rst='1';rv(portnum)<='0';rx_tick;
 else
  rv(portnum)<='0';rx_tick;ingress_done(portnum)<=command(portnum);
 end if;
 end process;
 end generate;
 physical_monitors:for portnum in 0 to P-1 generate
 monitor:process(clocks(portnum))
 variable idx:integer:=0;variable expected:std_logic_vector(7 downto 0);
 begin if rising_edge(clocks(portnum)) then
 if rst='1' then counts(portnum)<=0;idx:=0;else
  if tv(portnum)='1' and tr(portnum)='1' then
   assert exp_mask(portnum)='1' report "Unexpected physical egress" severity failure;
   if idx<7 then expected:=x"55";
   elsif idx=7 then expected:=x"D5";
   else
    assert idx<length_of(exp_id)+8 report "Physical frame too long" severity failure;
    expected:=byte_at(exp_id,idx-8);
   end if;
   assert txd(8*portnum+7 downto 8*portnum)=expected report "Physical frame byte mismatch" severity failure;
   idx:=idx+1;
  elsif tv(portnum)='0' and idx>0 then
   assert idx=length_of(exp_id)+8 report "Physical frame length mismatch" severity failure;
   idx:=0;counts(portnum)<=counts(portnum)+1;
  end if;

 end if;end if;end process;
 end generate;
 cpu_monitor:process(clk)
 variable ci:integer:=0;
 begin if rising_edge(clk) then
 if rst='1' then cpu_count<=0;ci:=0;else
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
 procedure inject(portnum,id:integer;limit:integer:=100000) is
 variable ticket:integer;
 begin ticket:=command(portnum)+1;frame_id(portnum)<=id;cut_at(portnum)<=limit;command(portnum)<=ticket;
 wait until ingress_done(portnum)=ticket;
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
 frame_id(0)<=4;frame_id(1)<=4;command(0)<=command(0)+1;command(1)<=command(1)+1;
 wait until ingress_done(0)=command(0) and ingress_done(1)=command(1);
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
 begin
 for i in 0 to 15 loop tick;end loop;rst<='0';
 for i in 0 to 255 loop tick;end loop;
 trial(0,0,true); -- unknown unicast, learnA;CPU receives FCS-free body
 trial(1,1,false); -- learned A destination;no CPU flooding
 trial(0,2,true); -- unknown destination
 trial(0,3,true); -- multicast
 trial(0,4,true); -- broadcast
 trial(0,5,false,true); -- bad FCS must not escape to any output
 trial(0,6,false); -- learned B,maximum1518-byte wire frame
 from_cpu(6); -- host injects body without FCS, hardware appends it
 if FLOOD_ONLY then trial(1,1,true);else host_destination;end if;
 concurrent; -- two simultaneous ingress frames contend for common outputs
 set_mask(2**(P+1)-1-2);masked_broadcast;
 trial(1,4,false,true); -- disabled ingress cannot inject into other ports
 set_mask(2**(P+1)-1);
 if FLOOD_ONLY then trial(0,7,true);else trial(0,7,false,true);end if;
 enabled(0)<='0';for i in 0 to 15 loop tick;end loop;
 trial(0,4,false,true); -- link-down ingress discarded
 enabled(0)<='1';for i in 0 to 15 loop tick;end loop;
 trial(0,4,true); -- recovery
 -- Reset while a frame is being received; incomplete packet must disappear.
 exp_mask<=(others=>'0');cpu_expected<='0';tick;
 inject(0,4,28); -- Driver keeps RX_VALID asserted until reset.
 rx_run(0)<='0';
 rst<='1';for i in 0 to 15 loop tick;end loop;rst<='0';
 for i in 0 to 255 loop tick;end loop;
 rx_run(0)<='1';for i in 0 to 63 loop tick;end loop;
 trial(0,0,true); -- reset clears old packet state/FDB initialization
 report "All tests completed.";wait;
 end process;
end;
