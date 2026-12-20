package com.instana.robotshop.shipping;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import javax.sql.DataSource;
import org.springframework.boot.jdbc.DataSourceBuilder;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Bean;

@Configuration
public class JpaConfig {
    private static final Logger logger = LoggerFactory.getLogger(JpaConfig.class);

    @Bean
    public DataSource getDataSource() {
        String dbHost = getenvOrDefault("DB_HOST", "mysql");
        String dbName = getenvOrDefault("DB_NAME", "cities");
        String dbUser = getenvOrDefault("DB_USER", "shipping");
        String dbPass = System.getenv("DB_PASS");
        if (dbPass == null || dbPass.isEmpty()) {
            throw new IllegalStateException("DB_PASS environment variable must be set");
        }
        String useSsl = getenvOrDefault("DB_SSL", "false");
        String publicKeyParam = "true".equalsIgnoreCase(useSsl) ? "" : "&allowPublicKeyRetrieval=true";

        String jdbcUrl = String.format(
            "jdbc:mysql://%s/%s?useSSL=%s%s&autoReconnect=true",
            dbHost, dbName, useSsl, publicKeyParam
        );

        logger.info("jdbc url {}", jdbcUrl);

        DataSourceBuilder bob = DataSourceBuilder.create();

        bob.driverClassName("com.mysql.cj.jdbc.Driver");
        bob.url(jdbcUrl);
        bob.username(dbUser);
        bob.password(dbPass);

        return bob.build();
    }

    private String getenvOrDefault(String key, String defaultValue) {
        String value = System.getenv(key);
        return (value == null || value.isEmpty()) ? defaultValue : value;
    }
}
