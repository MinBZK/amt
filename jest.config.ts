import type { Config } from "jest";

const config: Config = {
  verbose: true,
  passWithNoTests: true,
  testPathIgnorePatterns: ["/node_modules/", "/.venv/"],
};

export default config;
