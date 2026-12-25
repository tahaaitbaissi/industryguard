FROM eclipse-temurin:21-jre

ARG JAR_FILE
WORKDIR /app

RUN groupadd --system appgroup && useradd --system --gid appgroup appuser
COPY ${JAR_FILE} /app/app.jar
USER appuser

EXPOSE 8080
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-jar", "/app/app.jar"]
