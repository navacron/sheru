Settings in `config.json` override the defaults, but a section that appears in `config.json`
loses the defaults it does not mention. For example, setting only `database.host` loses
`database.port`. Fix `load_config` so sections are merged, at any depth.
