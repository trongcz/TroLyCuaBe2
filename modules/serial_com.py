import serial

def read_serial(port="COM3"):
    ser = serial.Serial(port, 9600)

    while True:
        data = ser.readline().decode()
        print("UART:", data)