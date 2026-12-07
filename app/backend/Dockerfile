FROM eclipse-temurin:21-jre

ARG JAR_FILE
WORKDIR /app

COPY ${JAR_FILE} /app/app.jar

EXPOSE 8080
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-jar", "/app/app.jar"]
