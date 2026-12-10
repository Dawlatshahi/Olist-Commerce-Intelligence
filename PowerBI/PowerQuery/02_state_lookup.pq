// Brazilian states with full name and macro-region (IBGE regions, English names)
let
    States = #table(type table [state = text, state_name = text, region = text], {
        {"AC","Acre","North"},{"AL","Alagoas","Northeast"},{"AP","Amapa","North"},{"AM","Amazonas","North"},
        {"BA","Bahia","Northeast"},{"CE","Ceara","Northeast"},{"DF","Distrito Federal","Central-West"},
        {"ES","Espirito Santo","Southeast"},{"GO","Goias","Central-West"},{"MA","Maranhao","Northeast"},
        {"MT","Mato Grosso","Central-West"},{"MS","Mato Grosso do Sul","Central-West"},{"MG","Minas Gerais","Southeast"},
        {"PA","Para","North"},{"PB","Paraiba","Northeast"},{"PR","Parana","South"},{"PE","Pernambuco","Northeast"},
        {"PI","Piaui","Northeast"},{"RJ","Rio de Janeiro","Southeast"},{"RN","Rio Grande do Norte","Northeast"},
        {"RS","Rio Grande do Sul","South"},{"RO","Rondonia","North"},{"RR","Roraima","North"},
        {"SC","Santa Catarina","South"},{"SP","Sao Paulo","Southeast"},{"SE","Sergipe","Northeast"},{"TO","Tocantins","North"}})
in
    States
