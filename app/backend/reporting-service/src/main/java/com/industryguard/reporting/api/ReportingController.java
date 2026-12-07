package com.industryguard.reporting.api;

import com.industryguard.reporting.service.ReportingService;
import com.industryguard.reporting.service.ReportingService.ReportSummary;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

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
    public ReportSummary summary(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return reportingService.summary(authorization);
    }
}
