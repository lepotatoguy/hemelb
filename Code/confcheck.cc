// This file is part of HemeLB and is Copyright (C)
// the HemeLB team and/or their institutions, as detailed in the
// file AUTHORS. This software is provided under the terms of the
// license in the file LICENSE.

#include <cmath>
#include <filesystem>
#include <iostream>
#include <memory>
#include <string>
#include <string_view>

#include "configuration/SimBuilder.h"
#include "configuration/SimConfig.h"
#include "geometry/Domain.h"
#include "lb/Lattices.h"
#include "net/IOCommunicator.h"
#include "net/MpiEnvironment.h"
#include "reporting/Timers.h"

namespace {
constexpr char const* USAGE =
    "Usage: hemelb-confcheck [--check-geometry] [-h|--help] input.xml";
}

int main(int argc, char* argv[])
{
  bool checkGeometry = false;
  std::string xmlPath;
  for (int i = 1; i < argc; ++i) {
    std::string_view arg(argv[i]);
    if (arg == "-h" || arg == "--help") {
      std::cout << USAGE << "\n\n"
                << "Validate a HemeLB XML configuration and report LBM stability\n"
                << "parameters (voxel size, timestep, relaxation time tau).\n\n"
                << "Options:\n"
                << "  --check-geometry  Also load the referenced .gmy file and\n"
                << "                    verify inlet/outlet ids against the XML.\n"
                << "  -h, --help        Show this help.\n";
      return 0;
    } else if (arg == "--check-geometry") {
      checkGeometry = true;
    } else if (!arg.empty() && arg[0] == '-') {
      std::cerr << "Unknown option: " << arg << "\n" << USAGE << std::endl;
      return 1;
    } else if (xmlPath.empty()) {
      xmlPath = std::string(arg);
    } else {
      std::cerr << "Unexpected extra argument: " << arg << "\n" << USAGE << std::endl;
      return 1;
    }
  }

  if (xmlPath.empty()) {
    std::cerr << "Missing configuration XML file.\n" << USAGE << std::endl;
    return 1;
  }

  hemelb::net::MpiEnvironment mpi(argc, argv);
  hemelb::net::MpiCommunicator commWorld = hemelb::net::MpiCommunicator::World();
  hemelb::net::IOCommunicator ioComms(commWorld);

  try {
    auto conf = hemelb::configuration::SimConfig::New(xmlPath);
    hemelb::configuration::SimBuilder builder(*conf);
    auto const lbm = builder.BuildLbmParams();
    auto const tau = lbm.GetTau();
    auto const& gmyPath = conf->GetDataFilePath();

    std::error_code ec;
    bool const gmyExists = std::filesystem::is_regular_file(gmyPath, ec) && !ec;

    if (ioComms.OnIORank()) {
      std::cout << "Configuration OK: " << xmlPath << "\n"
                << "  voxel_size:  " << lbm.GetVoxelSize() << " m\n"
                << "  step_length: " << lbm.GetTimeStep() << " s\n"
                << "  steps:       " << conf->GetTotalTimeSteps() << "\n"
                << "  viscosity:   " << lbm.GetEta() << " Pa s\n"
                << "  density:     " << lbm.GetFluidDensity() << " kg/m^3\n"
                << "  tau:         " << tau << "\n"
                << "  iolets:      " << conf->GetInlets().size() << " inlet(s), "
                << conf->GetOutlets().size() << " outlet(s)\n"
                << "  geometry:    " << gmyPath
                << (gmyExists ? " (found)" : " (not found)") << "\n";
    }

    if (!std::isfinite(tau) || tau <= 0.5) {
      if (ioComms.OnIORank()) {
        std::cerr << "Error: relaxation time tau=" << tau
                  << " must be finite and greater than 0.5 for LBM stability."
                  << std::endl;
      }
      return 1;
    }
    if (ioComms.OnIORank()) {
      if (tau < 0.52) {
        std::cerr << "Warning: relaxation time tau=" << tau
                  << " is very close to 0.5; LBGK simulations may become unstable. "
                  << "Consider increasing step_length or decreasing voxel_size."
                  << std::endl;
      } else if (tau > 2.0) {
        std::cerr << "Warning: relaxation time tau=" << tau
                  << " is above 2.0; bounce-back wall accuracy may degrade."
                  << std::endl;
      }
      if (!gmyExists && !checkGeometry) {
        std::cerr << "Warning: geometry file " << gmyPath
                  << " does not exist; pass --check-geometry once it is generated."
                  << std::endl;
      }
    }

    if (checkGeometry) {
      hemelb::reporting::Timers timings(ioComms);
      auto const& latInfo = hemelb::lb::DefaultLattice::GetLatticeInfo();
      auto gmyData = builder.ReadGmy(latInfo, timings, ioComms);
      hemelb::geometry::Domain domain(latInfo, gmyData, ioComms);
      hemelb::configuration::CheckIoletIds(
          domain, conf->GetInlets().size(), conf->GetOutlets().size(), ioComms);
      if (ioComms.OnIORank()) {
        std::cout << "Geometry check OK: " << domain.GetTotalFluidSites()
                  << " fluid sites across " << gmyData.GetBlockCount()
                  << " blocks.\n";
      }
    }
    return 0;
  } catch (std::exception const& e) {
    if (ioComms.OnIORank()) {
      std::cerr << "Error checking HemeLB configuration: " << e.what() << std::endl;
    }
    return 1;
  }
}
