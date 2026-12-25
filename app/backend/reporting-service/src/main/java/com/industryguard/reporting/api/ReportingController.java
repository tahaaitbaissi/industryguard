package com.industryguard.reporting.api;

import com.industryguard.common.error.ApiError;
import com.industryguard.reporting.service.ReportingService;
import com.industryguard.reporting.service.ReportingService.ReportSummary;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import java.util.UUID;

/**
 * Reporting endpoints.
 */
@RestController
@RequestMapping("/api/v1/reports")
public class ReportingController {

    private final ReportingService reportingService;

    public ReportingController(ReportingService reportingService) {
        this.reportingService = reportingService;
    }

    @GetMapping("/summary")
    public ReportSummary summary(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization,
                                 @RequestParam(required = false) UUID siteId) {
        return reportingService.summary(authorization, siteId);
    }

    @ExceptionHandler(MethodArgumentTypeMismatchException.class)
    public ResponseEntity<ApiError> invalidQueryParam(MethodArgumentTypeMismatchException exception,
                                                      HttpServletRequest request) {
        return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                .body(ApiError.of(HttpStatus.BAD_REQUEST.value(), "invalid-request",
                        "Invalid parameter: " + exception.getName(), request.getRequestURI()));
    }
}
