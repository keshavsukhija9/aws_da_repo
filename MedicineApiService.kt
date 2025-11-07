package com.medicinedetector.app.network

import com.medicinedetector.app.models.MedicineVerificationResponse
import retrofit2.Response
import retrofit2.http.GET
import retrofit2.http.Path
import retrofit2.http.Query

interface MedicineApiService {
    
    @GET("verify_qr")
    suspend fun verifyQrCode(@Query("data") qrData: String): Response<MedicineVerificationResponse>
    
    @GET("verify/{batchNumber}")
    suspend fun verifyBatchNumber(@Path("batchNumber") batchNumber: String): Response<MedicineVerificationResponse>
}