package com.medicinedetector.app.models

import com.google.gson.annotations.SerializedName

data class MedicineVerificationResponse(
    @SerializedName("status")
    val status: String,
    
    @SerializedName("message")
    val message: String,
    
    @SerializedName("batch_details")
    val batchDetails: BatchDetails?,
    
    @SerializedName("qr_code_url")
    val qrCodeUrl: String?
)

data class BatchDetails(
    @SerializedName("id")
    val id: Int,
    
    @SerializedName("batch_number")
    val batchNumber: String,
    
    @SerializedName("medicine_name")
    val medicineName: String,
    
    @SerializedName("manufacturing_date")
    val manufacturingDate: String,
    
    @SerializedName("expiry_date")
    val expiryDate: String,
    
    @SerializedName("manufacturer_name")
    val manufacturerName: String?,
    
    @SerializedName("created_at")
    val createdAt: String
)

data class ApiError(
    @SerializedName("error")
    val error: String,
    
    @SerializedName("message")
    val message: String?
)