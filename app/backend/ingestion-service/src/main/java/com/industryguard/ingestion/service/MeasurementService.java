package com.industryguard.ingestion.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.ingestion.api.dto.CreateMeasurementRequest;
import com.industryguard.ingestion.api.dto.MeasurementResponse;
import com.industryguard.ingestion.api.dto.MeasurementWindowResponse;
import com.industryguard.ingestion.domain.Measurement;
import com.industryguard.ingestion.repository.MeasurementRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.NoSuchElementException;
import java.util.Optional;
import java.util.UUID;

/**
 * Validates and stores measurements, then forwards the window to inference.
 */
@Service
public class MeasurementService {

    private final MeasurementRepository measurements;
    private final AssetClient assetClient;
    private final InferenceClient inferenceClient;
    private final ObjectMapper objectMapper;

    public MeasurementService(MeasurementRepository measurements, AssetClient assetClient,
                              InferenceClient inferenceClient, ObjectMapper objectMapper) {
        this.measurements = measurements;
        this.assetClient = assetClient;
        this.inferenceClient = inferenceClient;
        this.objectMapper = objectMapper;
    }

    /**
     * Idempotent intake: the same (sensor, capturedAt, window) returns the existing row.
     */
    @Transactional
    public MeasurementResponse ingest(CreateMeasurementRequest request, String authorization) {
        UUID tenantId = TenantContext.require();
        SensorDto sensor = assetClient.sensor(request.sensorId(), authorization);
        String checksum = checksum(request.window());

        Optional<Measurement> existing = measurements
                .findByTenantIdAndSensorIdAndCapturedAtAndChecksum(
                        tenantId, request.sensorId(), request.capturedAt(), checksum);
        if (existing.isPresent()) {
            return MeasurementResponse.from(existing.get(), true);
        }

        Measurement measurement = new Measurement(UUID.randomUUID(), tenantId, sensor.id(),
                sensor.assetId(), request.capturedAt(), request.samplingRateHz(),
                serialize(request.window()), checksum);
        measurements.save(measurement);

        inferenceClient.predict(sensor.assetId(), request.window(), authorization)
                .ifPresent(prediction -> measurement.markPredicted(
                        prediction.id(), prediction.label(), prediction.confidence()));
        return MeasurementResponse.from(measurement, false);
    }

    @Transactional(readOnly = true)
    public List<MeasurementResponse> list() {
        return measurements.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(measurement -> MeasurementResponse.from(measurement, false))
                .toList();
    }

    @Transactional(readOnly = true)
    public MeasurementResponse get(UUID id) {
        return measurements.findByIdAndTenantId(id, TenantContext.require())
                .map(measurement -> MeasurementResponse.from(measurement, false))
                .orElseThrow(() -> new NoSuchElementException("Measurement not found"));
    }

    /**
     * Returns the raw window of one stored measurement for the calling tenant.
     */
    @Transactional(readOnly = true)
    public MeasurementWindowResponse getWindow(UUID id) {
        Measurement measurement = measurements.findByIdAndTenantId(id, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Measurement not found"));
        return new MeasurementWindowResponse(measurement.getId(), measurement.getSensorId(),
                measurement.getAssetId(), measurement.getCapturedAt(),
                parseWindow(measurement.getWindowData()));
    }

    private List<Double> parseWindow(String json) {
        try {
            return objectMapper.readValue(json, new TypeReference<List<Double>>() {
            });
        } catch (JsonProcessingException malformed) {
            throw new IllegalStateException("Stored measurement window is malformed", malformed);
        }
    }

    private String serialize(List<Double> window) {
        try {
            return objectMapper.writeValueAsString(window);
        } catch (JsonProcessingException impossible) {
            throw new IllegalStateException("Cannot serialize the window", impossible);
        }
    }

    private String checksum(List<Double> window) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            for (Double value : window) {
                digest.update(Double.toString(value).getBytes(StandardCharsets.UTF_8));
                digest.update((byte) ',');
            }
            return HexFormat.of().formatHex(digest.digest());
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException("SHA-256 is not available", impossible);
        }
    }
}
