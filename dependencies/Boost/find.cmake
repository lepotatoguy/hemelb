# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.
include_guard()

# Try Boost's upstream CMake config first (avoids deprecated FindBoost under
# CMake 3.30+ / CMP0167).
find_package(Boost 1.77 CONFIG QUIET OPTIONAL_COMPONENTS headers)

# Header-only Boost builds (such as the bundled Boost 1.77 built via b2) do not
# install BoostConfig.cmake. Fall back to locating boost/version.hpp directly
# and verifying BOOST_VERSION >= 107700 (1.77.0).
if(NOT Boost_FOUND)
  find_path(Boost_INCLUDE_DIR
    NAMES boost/version.hpp
    HINTS "${HEMELB_DEPENDENCIES_INSTALL_PREFIX}/include"
  )
  if(Boost_INCLUDE_DIR AND EXISTS "${Boost_INCLUDE_DIR}/boost/version.hpp")
    file(STRINGS "${Boost_INCLUDE_DIR}/boost/version.hpp" _boost_ver_line
      REGEX "^#define BOOST_VERSION [0-9]+")
    if(_boost_ver_line MATCHES "BOOST_VERSION ([0-9]+)")
      set(_boost_ver_num "${CMAKE_MATCH_1}")
      if(_boost_ver_num GREATER_EQUAL 107700)
        set(Boost_FOUND TRUE)
        set(Boost_INCLUDE_DIRS "${Boost_INCLUDE_DIR}")
      endif()
    endif()
  endif()
endif()

if(Boost_FOUND AND NOT TARGET Boost::headers)
  add_library(Boost::headers INTERFACE IMPORTED)
  if(TARGET Boost::boost)
    target_link_libraries(Boost::headers INTERFACE Boost::boost)
  elseif(DEFINED Boost_INCLUDE_DIRS)
    target_include_directories(Boost::headers INTERFACE ${Boost_INCLUDE_DIRS})
  endif()
endif()

if(NOT Boost_FOUND AND "$ENV{DEPS_FIND_MODE_Boost}" MATCHES "REQUIRED")
  message(FATAL_ERROR "Could not find Boost >= 1.77 (checked BoostConfig.cmake and boost/version.hpp)")
endif()
