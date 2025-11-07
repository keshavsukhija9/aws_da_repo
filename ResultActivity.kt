package com.medicinedetector.app

import android.content.Intent
import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.medicinedetector.app.databinding.ActivityResultBinding

class ResultActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityResultBinding
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityResultBinding.inflate(layoutInflater)
        setContentView(binding.root)
        
        displayResults()
        setupUI()
    }
    
    private fun displayResults() {
        val status = intent.getStringExtra("status") ?: "unknown"
        val message = intent.getStringExtra("message") ?: "Unknown result"
        val medicineName = intent.getStringExtra("medicine_name")
        val batchNumber = intent.getStringExtra("batch_number")
        val manufacturingDate = intent.getStringExtra("manufacturing_date")
        val expiryDate = intent.getStringExtra("expiry_date")
        val manufacturerName = intent.getStringExtra("manufacturer_name")
        
        // Set result status
        when (status.lowercase()) {
            "authentic", "genuine" -> {
                binding.ivResultIcon.setImageResource(R.drawable.ic_check_circle)
                binding.ivResultIcon.setColorFilter(ContextCompat.getColor(this, android.R.color.holo_green_dark))
                binding.tvResultStatus.text = "✓ AUTHENTIC"
                binding.tvResultStatus.setTextColor(ContextCompat.getColor(this, android.R.color.holo_green_dark))
                binding.cardResult.setCardBackgroundColor(ContextCompat.getColor(this, R.color.success_light))
            }
            "fake", "counterfeit", "invalid" -> {
                binding.ivResultIcon.setImageResource(R.drawable.ic_cancel)
                binding.ivResultIcon.setColorFilter(ContextCompat.getColor(this, android.R.color.holo_red_dark))
                binding.tvResultStatus.text = "✗ COUNTERFEIT"
                binding.tvResultStatus.setTextColor(ContextCompat.getColor(this, android.R.color.holo_red_dark))
                binding.cardResult.setCardBackgroundColor(ContextCompat.getColor(this, R.color.error_light))
            }
            else -> {
                binding.ivResultIcon.setImageResource(R.drawable.ic_help)
                binding.ivResultIcon.setColorFilter(ContextCompat.getColor(this, android.R.color.holo_orange_dark))
                binding.tvResultStatus.text = "? UNKNOWN"
                binding.tvResultStatus.setTextColor(ContextCompat.getColor(this, android.R.color.holo_orange_dark))
                binding.cardResult.setCardBackgroundColor(ContextCompat.getColor(this, R.color.warning_light))
            }
        }
        
        binding.tvResultMessage.text = message
        
        // Display medicine details if available
        if (!medicineName.isNullOrEmpty()) {
            binding.layoutMedicineDetails.visibility = android.view.View.VISIBLE
            binding.tvMedicineName.text = medicineName
            binding.tvBatchNumber.text = batchNumber ?: "N/A"
            binding.tvManufacturingDate.text = manufacturingDate ?: "N/A"
            binding.tvExpiryDate.text = expiryDate ?: "N/A"
            binding.tvManufacturerName.text = manufacturerName ?: "N/A"
        } else {
            binding.layoutMedicineDetails.visibility = android.view.View.GONE
        }
    }
    
    private fun setupUI() {
        binding.btnScanAnother.setOnClickListener {
            val intent = Intent(this, ScanActivity::class.java)
            startActivity(intent)
            finish()
        }
        
        binding.btnHome.setOnClickListener {
            val intent = Intent(this, MainActivity::class.java)
            intent.flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_NEW_TASK
            startActivity(intent)
            finish()
        }
        
        binding.btnBack.setOnClickListener {
            finish()
        }
    }
}