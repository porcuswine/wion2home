#pragma once
#include <ESP8266WiFi.h>
extern "C" {
#include "user_interface.h"
}
inline void wion_preserve_mac() {
 WiFi.persistent(false);WiFi.mode(WIFI_STA);
 uint8_t address[6]={0x38,0x2b,0x78,0x00,0x00,0x01};
 if(!wifi_set_macaddr(STATION_IF,address)){WiFi.mode(WIFI_OFF);for(;;)delay(1000);}
}
