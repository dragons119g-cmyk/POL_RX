#include <Arduino.h>
#include <Wire.h>
#include <USB.h>

namespace {
constexpr uint8_t I2C_ADDRESS = 0x62;
constexpr int I2C_SDA_PIN = 6;
constexpr int I2C_SCL_PIN = 5;
constexpr int I2C_INT_PIN = 17;
constexpr uint32_t I2C_INT_LOW_MS = 10;
constexpr size_t MAX_I2C_BYTES = 32;
constexpr size_t RX_QUEUE_SIZE = 8;
constexpr size_t USB_LINE_SIZE = 128;

struct I2cFrame {
  uint32_t timestamp;
  uint8_t length;
  uint8_t data[MAX_I2C_BYTES];
};

volatile I2cFrame rxQueue[RX_QUEUE_SIZE];
volatile uint8_t rxHead = 0;
volatile uint8_t rxTail = 0;
volatile bool captureEnabled = false;
volatile bool settingsReady = false;

uint8_t responseBuffer[MAX_I2C_BYTES];
uint8_t responseLength = 0;
uint8_t mode10Response = 0x01;
uint8_t mode7Response[MAX_I2C_BYTES] = {0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0xB0};
uint8_t mode7Length = 7;
uint8_t mode8Response[MAX_I2C_BYTES] = {0x31, 0x41, 0x32, 0x42, 0x33, 0x82, 0x1A, 0x00, 0x00, 0x00};
uint8_t mode8Length = 10;
uint8_t mode9Response[MAX_I2C_BYTES] = {0x02, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
uint8_t mode9Length = 11;
String usbLine;

void setResponse(const uint8_t* data, uint8_t length) {
  responseLength = length;
  memcpy(responseBuffer, data, responseLength);
}

void startAdifIrq() {
  digitalWrite(I2C_INT_PIN, LOW);
  delay(I2C_INT_LOW_MS);
  digitalWrite(I2C_INT_PIN, HIGH);
  Serial.println("I2C_INT,PULSE,LOW_MS=10");
}

void selectModeResponse(const uint8_t* data, uint8_t length) {
  setResponse(data, length);
}

void queueReceivedFrame(int byteCount) {
  I2cFrame frame{};
  frame.timestamp = millis();
  while (Wire1.available() && frame.length < MAX_I2C_BYTES) {
    frame.data[frame.length++] = static_cast<uint8_t>(Wire1.read());
  }
  while (Wire1.available()) {
    Wire1.read();
  }

  if (frame.length >= 3 && frame.data[0] == 0xF8 && frame.data[1] == 0x00) {
    switch (frame.data[2]) {
      case 0x0A:
        responseBuffer[0] = mode10Response;
        responseLength = 1;
        break;
      case 0x07:
        selectModeResponse(mode7Response, mode7Length);
        break;
      case 0x08:
        selectModeResponse(mode8Response, mode8Length);
        break;
      case 0x09:
        selectModeResponse(mode9Response, mode9Length);
        break;
      default:
        break;
    }
  }

  if (!captureEnabled) {
    return;
  }

  uint8_t nextHead = static_cast<uint8_t>((rxHead + 1) % RX_QUEUE_SIZE);
  if (nextHead == rxTail) {
    return;
  }

  rxQueue[rxHead].timestamp = frame.timestamp;
  rxQueue[rxHead].length = frame.length;
  for (uint8_t index = 0; index < frame.length; ++index) {
    rxQueue[rxHead].data[index] = frame.data[index];
  }
  rxHead = nextHead;
  (void)byteCount;
}

void sendResponse() {
  Wire1.write(responseBuffer, responseLength);
}

void printHex(const uint8_t* data, uint8_t length) {
  for (uint8_t index = 0; index < length; ++index) {
    if (index > 0) {
      Serial.print(' ');
    }
    if (data[index] < 0x10) {
      Serial.print('0');
    }
    Serial.print(data[index], HEX);
  }
}

void reportFrame(const I2cFrame& frame) {
  Serial.print("RX,");
  Serial.print(frame.timestamp);
  Serial.print(',');
  Serial.print(frame.length);
  Serial.print(',');
  printHex(frame.data, frame.length);
  Serial.println();
}

bool parseHexByte(const String& text, uint8_t& value) {
  if (text.length() != 2) {
    return false;
  }
  char* end = nullptr;
  unsigned long parsed = strtoul(text.c_str(), &end, 16);
  if (*end != '\0' || parsed > 0xFF) {
    return false;
  }
  value = static_cast<uint8_t>(parsed);
  return true;
}

void handleSendCommand(const String& command) {
  responseLength = 0;
  int start = command.indexOf(',') + 1;
  while (start > 0 && start < command.length() && responseLength < MAX_I2C_BYTES) {
    int separator = command.indexOf(',', start);
    String token = separator < 0 ? command.substring(start) : command.substring(start, separator);
    uint8_t value = 0;
    if (!parseHexByte(token, value)) {
      responseLength = 0;
      Serial.println("ERR,SEND_FORMAT");
      return;
    }
    responseBuffer[responseLength++] = value;
    start = separator < 0 ? -1 : separator + 1;
  }
  Serial.print("SENT,");
  Serial.println(responseLength);
}

bool parseResponseCommand(const String& command, uint8_t* target, uint8_t& targetLength) {
  targetLength = 0;
  int start = command.indexOf(',') + 1;
  while (start > 0 && start < command.length() && targetLength < MAX_I2C_BYTES) {
    int separator = command.indexOf(',', start);
    String token = separator < 0 ? command.substring(start) : command.substring(start, separator);
    uint8_t value = 0;
    if (!parseHexByte(token, value)) {
      targetLength = 0;
      return false;
    }
    target[targetLength++] = value;
    start = separator < 0 ? -1 : separator + 1;
  }
  return targetLength > 0;
}

void handleModeCommand(const String& command) {
  int separator = command.indexOf(',', 5);
  int mode = command.substring(5, separator).toInt();
  uint8_t* target = nullptr;
  uint8_t* length = nullptr;
  if (mode == 10) {
    String payload = command.substring(separator + 1);
    uint8_t value = 0;
    if (!parseHexByte(payload, value) || value > 1) {
      Serial.println("ERR,MODE10_VALUE_MUST_BE_00_OR_01");
      return;
    }
    mode10Response = value;
    Serial.print("MODE,SET,10,");
    Serial.println(mode10Response, HEX);
    return;
  }
  if (mode == 7) { target = mode7Response; length = &mode7Length; }
  else if (mode == 8) { target = mode8Response; length = &mode8Length; }
  else if (mode == 9) { target = mode9Response; length = &mode9Length; }
  else { Serial.println("ERR,MODE_MUST_BE_7_8_9"); return; }
  String payload = command.substring(separator + 1);
  if (!parseResponseCommand("X," + payload, target, *length)) {
    Serial.println("ERR,MODE_DATA_FORMAT");
    return;
  }
  Serial.print("MODE,SET,");
  Serial.print(mode);
  Serial.print(",");
  Serial.println(*length);
}

void handleConfigReady() {
  settingsReady = true;
  Serial.println("CONFIG,READY");
}

void handleUsbCommand(const String& command) {
  if (command == "START") {
    if (!settingsReady) {
      Serial.println("ERR,CONFIG_NOT_READY");
      return;
    }
    noInterrupts();
    rxHead = 0;
    rxTail = 0;
    captureEnabled = true;
    interrupts();
    startAdifIrq();
    Serial.println("STARTED");
  } else if (command == "STOP") {
    captureEnabled = false;
    Serial.println("STOPPED");
  } else if (command.startsWith("SEND,")) {
    handleSendCommand(command);
  } else if (command.startsWith("MODE,")) {
    handleModeCommand(command);
  } else if (command == "CONFIG_READY") {
    handleConfigReady();
  } else if (command == "STATUS") {
    Serial.print("STATUS,");
    Serial.print(captureEnabled ? "RUNNING" : "IDLE");
    Serial.print(",I2C=0x");
    Serial.println(I2C_ADDRESS, HEX);
  } else if (command == "PING") {
    Serial.println("PONG,POL_RX_USB");
  } else if (command.length() > 0) {
    Serial.println("ERR,UNKNOWN_COMMAND");
  }
}

void readUsb() {
  while (Serial.available()) {
    char character = static_cast<char>(Serial.read());
    if (character == '\n' || character == '\r') {
      if (usbLine.length() > 0) {
        handleUsbCommand(usbLine);
        usbLine = "";
      }
    } else if (usbLine.length() < USB_LINE_SIZE - 1) {
      usbLine += character;
    } else {
      usbLine = "";
      Serial.println("ERR,LINE_TOO_LONG");
    }
  }
}

void reportQueuedFrames() {
  I2cFrame frame{};
  bool hasFrame = false;

  noInterrupts();
  if (rxTail != rxHead) {
    frame.timestamp = rxQueue[rxTail].timestamp;
    frame.length = rxQueue[rxTail].length;
    for (uint8_t index = 0; index < frame.length; ++index) {
      frame.data[index] = rxQueue[rxTail].data[index];
    }
    rxTail = static_cast<uint8_t>((rxTail + 1) % RX_QUEUE_SIZE);
    hasFrame = true;
  }
  interrupts();

  if (hasFrame) {
    reportFrame(frame);
  }
}
}  // namespace

void setup() {
  Serial.begin(115200);
  USB.productName("POL_RX_USB");
  USB.manufacturerName("POL");
  USB.begin();

  pinMode(I2C_INT_PIN, OUTPUT);
  digitalWrite(I2C_INT_PIN, HIGH);

  Wire1.begin(I2C_ADDRESS, I2C_SDA_PIN, I2C_SCL_PIN, 400000);
  Wire1.onReceive(queueReceivedFrame);
  Wire1.onRequest(sendResponse);

  Serial.println("BOOT,POL_RX_USB");
  Serial.println("READY,I2C_SLAVE=0x62,SDA=6,SCL=5,I2C_INT=17");
}

void loop() {
  readUsb();
  reportQueuedFrames();
}
