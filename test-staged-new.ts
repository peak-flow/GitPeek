interface Config {
  port: number;
  host: string;
  debug: boolean;
}

export function createConfig(overrides: Partial<Config> = {}): Config {
  return {
    port: 3000,
    host: "localhost",
    debug: false,
    ...overrides,
  };
}

export function validateConfig(config: Config): boolean {
  if (config.port < 0 || config.port > 65535) return false;
  if (!config.host) return false;
  return true;
}
