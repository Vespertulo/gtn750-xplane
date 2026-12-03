// Runs the plugin as a desktop web server on a stub XPLM, for tests without X-Plane:
//   GTN_XPLANE=<X-Plane-like folder> GTN_PLUGIN_PATH=<plugin folder>/lin_x64/GTN750.xpl ./gtn750_test_server
#include <atomic>
#include <chrono>
#include <csignal>
#include <thread>

#include "XPLMDefs.h"
#include "XPLMDataAccess.h"
#include "xplm_stub.h"

extern "C" {
PLUGIN_API int XPluginStart(char*, char*, char*);
PLUGIN_API int XPluginEnable();
PLUGIN_API void XPluginDisable();
PLUGIN_API void XPluginStop();
}

static std::atomic<bool> running{true};

int main() {
    std::signal(SIGINT, [](int) { running = false; });
    std::signal(SIGTERM, [](int) { running = false; });
    // A C172 G1000 sitting near David (MPDA), Panama.
    stub_set_text("sim/aircraft/view/acf_relative_path", "Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP_G1000.acf");
    stub_set_text("sim/cockpit2/radios/indicators/gps_nav_id", "");
    stub_set_text("sim/cockpit2/radios/indicators/nav1_nav_id", "DAV");
    stub_set_text("sim/cockpit2/radios/indicators/nav1_dme_id", "DAV");
    stub_set_text("sim/cockpit2/radios/indicators/nav2_nav_id", "");
    stub_set_number("sim/flightmodel/position/latitude", 8.30, xplmType_Double);
    stub_set_number("sim/flightmodel/position/longitude", -82.50, xplmType_Double);
    stub_set_number("sim/flightmodel/position/elevation", 914.4, xplmType_Double);
    stub_set_number("sim/cockpit2/radios/actuators/HSI_source_select_pilot", 2, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/com1_frequency_hz_833", 119100, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/com1_standby_frequency_hz_833", 122800, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/com2_frequency_hz_833", 121500, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/com2_standby_frequency_hz_833", 118300, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/nav1_frequency_hz", 11430, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/nav2_frequency_hz", 11000, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/nav2_standby_frequency_hz", 11320, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/adf1_frequency_hz", 362, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/adf1_standby_frequency_hz", 400, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/adf1_power", 2, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/audio_com_selection", 6, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/indicators/nav1_has_dme", 1, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/indicators/nav1_dme_distance_nm", 12.4, xplmType_Float);
    stub_set_number("sim/cockpit2/radios/actuators/nav1_standby_frequency_hz", 11430, xplmType_Int);
    stub_set_number("sim/cockpit2/radios/actuators/transponder_code", 1200, xplmType_Int);
    stub_set_number("sim/aircraft/engine/acf_num_engines", 1, xplmType_Int);
    stub_set_array("sim/cockpit2/engine/indicators/engine_speed_rpm", {2300, 0}, xplmType_FloatArray);
    stub_set_array("sim/cockpit2/engine/indicators/fuel_flow_kg_sec", {0.0095, 0}, xplmType_FloatArray);
    stub_set_number("sim/flightmodel/weight/m_fuel_total", 120, xplmType_Float);
    char name[256], sig[256], desc[256];
    XPluginStart(name, sig, desc);
    XPluginEnable();
    while (running) {
        stub_run_flight_loop();
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }
    XPluginDisable();
    XPluginStop();
    return 0;
}
