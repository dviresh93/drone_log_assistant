def find_diff_filenams(processing_op, logging_op): 
    file_names_diff=[]

    for idx in range(len(processing_op)):
        if  processing_op[idx] not in logging_op: 
            print("file not logged", processing_op[idx])
            file_names_diff.append(processing_op[idx])
    print("total number of files not logged:", len(processing_op))

def get_filenames(text, filetype):
    file_names=[]
 
    for line in text:
        if filetype == "logging" and line contains Log: ulgs/:
            then this is the filename, which ends with .ulgs
            append that filenaems to file_names
        elif 

    return filenames 

def main(): 
    # open file with name processing_output.txt, and store the output in processing_txt
    # open file with name logging_output.txt, and store the output in logging_txt

    processing_filenames=get_filenames(processing_txt, "processing")
    logging_filenames=get_filenames(logging_txt, "logging")

    find_diff_filenams(processing_filenames, logging_filenames)