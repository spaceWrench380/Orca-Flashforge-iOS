// orca-core-cli (Flashforge AD5X slice-proof variant).
//
// Derived from Toemeler/Orca-iOS-ipa ios/orca-core-cli.cpp (AGPL-3.0):
// loads a mesh, slices, writes G-code. Difference: an optional third
// argument is a flat preset JSON (machine+process+filament, inherits
// already resolved host-side by port/scripts/flatten-ad5x-presets.py)
// loaded into the print config before slicing. Unknown keys and value
// substitutions are printed, not hidden: that report is the proof of
// whether 2.3-era Flashforge preset keys survive the newer upstream
// config schema. Copied over src/orca-core-cli.cpp by the slice-proof
// workflow so patch 0007's guarded target builds it unchanged.
#include <cstdio>
#include <map>
#include <string>
#include "libslic3r/libslic3r.h"
#include "libslic3r/Model.hpp"
#include "libslic3r/Print.hpp"
#include "libslic3r/PrintConfig.hpp"
#include "libslic3r/GCode/GCodeProcessor.hpp"

using namespace Slic3r;

int main(int argc, char **argv)
{
    if (argc < 3) {
        std::fprintf(stderr, "usage: %s <input.stl> <output.gcode> [flat-preset.json]\n", argv[0]);
        return 2;
    }
    const std::string in = argv[1], out = argv[2];
    std::printf("orca-core-cli: libslic3r %s on iOS\n", SLIC3R_VERSION);

    DynamicPrintConfig config = DynamicPrintConfig::full_print_config();

    if (argc >= 4) {
        const std::string preset = argv[3];
        ConfigSubstitutionContext ctxt{ ForwardCompatibilitySubstitutionRule::Enable };
        std::map<std::string, std::string> key_values;
        std::string reason;
        const int ret = config.load_from_json(preset, ctxt, true, key_values, reason);
        std::printf("preset %s: load_from_json ret=%d reason=%s\n",
                    preset.c_str(), ret, reason.c_str());
        if (ret != 0)
            return 1;
        std::printf("preset substitutions: %zu\n", ctxt.substitutions.size());
        for (const ConfigSubstitution &sub : ctxt.substitutions)
            std::printf("  substituted %s: %s -> %s\n",
                        sub.opt_def ? sub.opt_def->opt_key.c_str() : "?",
                        sub.old_value.c_str(),
                        sub.new_value ? sub.new_value->serialize().c_str() : "?");
        std::printf("preset unrecognized keys: %zu\n", ctxt.unrecogized_keys.size());
        for (const std::string &key : ctxt.unrecogized_keys)
            std::printf("  unrecognized %s\n", key.c_str());
        std::printf("printer_model=%s layer_height=%f\n",
                    config.opt_string("printer_model").c_str(),
                    config.opt_float("layer_height"));
    }

    Model model;
    try {
        model = Model::read_from_file(in, &config);
    } catch (const std::exception &e) {
        std::fprintf(stderr, "load failed: %s\n", e.what());
        return 1;
    }
    for (ModelObject *o : model.objects)
        o->ensure_on_bed();
    std::printf("loaded %zu object(s)\n", model.objects.size());

    Print print;
    print.apply(model, config);
    StringObjectException warn = print.validate();
    if (!warn.string.empty())
        std::printf("validate: %s\n", warn.string.c_str());

    try {
        print.process();
        GCodeProcessorResult result;
        print.export_gcode(out, &result, nullptr);
    } catch (const std::exception &e) {
        std::fprintf(stderr, "slicing failed: %s\n", e.what());
        return 1;
    }
    std::printf("OK: wrote %s\n", out.c_str());
    return 0;
}
