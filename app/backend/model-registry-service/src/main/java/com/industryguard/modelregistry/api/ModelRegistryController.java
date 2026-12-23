package com.industryguard.modelregistry.api;

import com.industryguard.modelregistry.api.dto.CreateModelRequest;
import com.industryguard.modelregistry.api.dto.ModelVersionResponse;
import com.industryguard.modelregistry.service.ModelRegistryService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Model registry endpoints.
 */
@RestController
@RequestMapping("/api/v1/models")
public class ModelRegistryController {

    private final ModelRegistryService modelRegistryService;

    public ModelRegistryController(ModelRegistryService modelRegistryService) {
        this.modelRegistryService = modelRegistryService;
    }

    @PostMapping
    public ModelVersionResponse create(@Valid @RequestBody CreateModelRequest request) {
        return modelRegistryService.create(request);
    }

    @GetMapping
    public List<ModelVersionResponse> list() {
        return modelRegistryService.list();
    }

    @GetMapping("/production")
    public ModelVersionResponse production(@RequestParam String name) {
        return modelRegistryService.production(name);
    }

    @PostMapping("/{id}/promote")
    @PreAuthorize("hasRole('ADMIN')")
    public ModelVersionResponse promote(@PathVariable UUID id) {
        return modelRegistryService.promote(id);
    }
}
