import React from 'react';

// ================================================================
//  UNIVERSAL LOGO — Change this ONE value to update ALL logos
//  Paste your BASE64 string below, e.g.:
//    "data:image/png;base64,iVBORw0KGgo..."
//  Leave empty to use the default generated logo.
// ================================================================
const CUSTOM_LOGO_BASE64 = "";

const DEFAULT_LOGO_URL = "https://static.prod-images.emergentagent.com/jobs/1627fb97-badd-492a-842b-555962568a2c/images/c281adc3a98b1f510165109cf1fab01832960d9a2305425f297cf49d9fd9a9a3.png";

// Single source of truth for logo URL
export const LOGO_SRC = CUSTOM_LOGO_BASE64 || DEFAULT_LOGO_URL;

export const ShurikenLogo = ({ size = 40, className = "" }) => (
  <img
    data-testid="shuriken-logo"
    src={LOGO_SRC}
    alt="Shuriken"
    width={size}
    height={size}
    className={`object-contain ${className}`}
  />
);

export const ShurikenIcon = ({ size = 24, className = "" }) => (
  <img
    data-testid="shuriken-icon"
    src={LOGO_SRC}
    alt="S"
    width={size}
    height={size}
    className={`object-contain ${className}`}
  />
);

export default ShurikenLogo;
