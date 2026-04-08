#bibliotecas e imports
import network
from umqtt.simple import MQTTClient
from machine import Pin #uso dos GPIO's

import time
import json #uso do JSON

import dht #uso do DHT22

# CONFIGURAÇÕES DO WIFI E BROKER #
SSID = "Office" # <-- Wi-Fi: nome da rede
SENHA = "PM55CS35" # <-- Wi-Fi: senha
BROKER = "broker.hivemq.com" # <-- broker usado
PORTA = 1883 # <-- porta usada
CLIENT_ID = "grupo6-dh22-teste" # Nome do cliente 
TOPICO_PUBLICAR = "gp6/micro/dados1" # Micro publica aqui
TOPICO_ASSINAR = "gp6/pc/comandos1" # Micro recebe daqui

#Declaração do led 
led = Pin(18,Pin.OUT)
led_estado = False

# Declaração do DHT22 integrado
sensor = dht.DHT22(Pin(17, Pin.IN, Pin.PULL_UP))

# ---- Conexao Wi-Fi ----
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)#faz com que o esp32 torne um dispositivo conectável a um roteador (como por exemplo um celular
    wlan.active(True)#Ativa o wifi do esp32
    
    if not wlan.isconnected(): #se a placa estiver conectada, ela não tenta conexão, mas se não estiver, ela tenta conexão
        print("Conectando ao Wi-Fi...")
        wlan.connect(SSID, SENHA)#ocorre a verificação das "credencias" do wifi (como o nome e senha)
        tentativas = 0
        while not wlan.isconnected() and tentativas < 20: #enquanto o wifi não estiver conectado, no terminal será exibido no número de tentativas
            time.sleep(1)
            tentativas += 1
            print(f" Tentativa {tentativas}/20...")
    if wlan.isconnected(): #se conectar exibe a mensagem e o IP que o roteador forneceeu
        print(f"Wi-Fi conectado! IP: {wlan.ifconfig()[0]}")
        return True
    else:# se não conectar exibe a mensagem, e o código falha 
        print("ERRO: Nao foi possivel conectar ao Wi-Fi")
        return False
    
    
# ---- Callback de mensagens recebidas ----
def callback_mensagem(topico, mensagem,):# essa função é executada quando recebe alguma mensagem do broker 
    
    global led_estado
    topico = topico.decode("utf-8")#traduz os bytes para strings
    payload = mensagem.decode("utf-8")#traduz os bytes para strings
    print(f"[MICRO] Recebido em '{topico}': {payload}")#exibe o tópico e o comando recebidos 
    
    try:
        dados = json.loads(payload)# transforma a mensagem em JSON
        comando = dados.get("comando", "")# recebe o dado traduzido, e se corresponder a um comando existente ele lê, caso o contrário ele retorna nada
        
        #Lógica principal do programa
        if comando == "led_on":# se o comando for "led_on" aciona o led, e exibe uma mensagem
            led.value(1)
            led_estado = True
            print("[MICRO] LED ligado!")
            publicar_estado()#publica no broker que o led foi ligado
            
        elif comando == "led_off":#se o comando for "led_off" desliga o led, e exibe uma mensagem
            led.value(0)
            led_estado = False
            print("[MICRO] LED desligado!")
            publicar_estado()#publica no broker que o led foi desligado
           
        elif comando == "status":# se o comando for "status", ele publica (sem o intervalo de espera) os dados do dht22
            
             publicar_dados_sensor()
            
        else:#caso o comando for desconhecido, ele exibe a mensagem abaixo
            print(f"[MICRO] Comando desconhecido: {comando}")
            
    except Exception as e:#tratamento de erro caso a mensagem não seja um JSON válido, em vez de dar pau, ele continua rodando até o comando certo
        print(f"[MICRO] Erro ao processar: {e}")
        
# ---- Funcoes de publicacao ----
def publicar_estado():# publica no broker o estafo do led
    estado = "ligado" if led_estado else "desligado"
    msg = json.dumps({"led": estado}) #armazena o estado 
    client.publish(TOPICO_PUBLICAR, msg)#publica a mensagem 
    print(f"[MICRO] Publicado: {msg}")
    
def publicar_dados_sensor():#publica os dados do sensor

    sensor.measure()#captura os dados 
    temp = sensor.temperature()#armazena os dados de temperatua
    hum = sensor.humidity()#armazena os dados de humidade
        
    dados = {
        "temperatura": temp,
        "umidade": hum,
        "led": "ligado" if led_estado else "desligado"
    }# variavel para mandar os dados para o broker
    
    msg = json.dumps(dados)# traduz a mensagem 
    client.publish(TOPICO_PUBLICAR, msg)#publica a mensagwm 
    print(f"[MICRO] Dados publicados: {msg}")
# ---- Conexao e loop principal ----
if not conectar_wifi(): # se nao conectar no wifi, o sistema "desliga"
    print("Abortando: sem Wi-Fi.")
    raise SystemExit
 
print("[MICRO] Conectando ao broker MQTT...")# testa a conexão com o broker
client = MQTTClient(CLIENT_ID, BROKER, port=PORTA)
client.set_callback(callback_mensagem)
client.connect()

print(f"[MICRO] Conectado a {BROKER}")#confirma que está conectado ao broker 
client.subscribe(TOPICO_ASSINAR)#se inscreve nos tópicos 
print(f"[MICRO] Inscrito em: {TOPICO_ASSINAR}")
print("[MICRO] Aguardando comandos...\n")

# Loop principal
contador = 0
try:
    while True:
# Verifica novas mensagens
        client.check_msg()
        
# A cada 30 segundos, publica dados automaticamente
        contador += 1
        if contador >= 30:
            publicar_dados_sensor()
            contador = 0
            time.sleep(1)
except KeyboardInterrupt:#interrompe o programa, de acordo com a ação do usuário
    print("\n[MICRO] Interrompido pelo usuario.")
finally:
    client.disconnect()#desconecta do broker
    print("[MICRO] Desconectado do broker.")

