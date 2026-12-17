package com.sublumen.devlog.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
public class WebConfig implements WebMvcConfigurer {

    private final String[] allowedOrigins;
    private final String adminToken;

    public WebConfig(
            @Value("${sublumen.cors.allowed-origins:https://sublumen.xyz,http://localhost:8080}") String[] allowedOrigins,
            @Value("${sublumen.admin-token:${SUBLUMEN_ADMIN_TOKEN:}}") String adminToken) {
        this.allowedOrigins = allowedOrigins;
        this.adminToken = adminToken;
    }

    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/**")
                .allowedOrigins(allowedOrigins)
                .allowedMethods("GET", "POST", "PATCH", "DELETE")
                .allowedHeaders("Content-Type", AdminTokenInterceptor.HEADER);
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(new AdminTokenInterceptor(adminToken)).addPathPatterns("/api/**");
    }
}
